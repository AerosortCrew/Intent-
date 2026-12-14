import json
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import or_, inspect, text
from jose import JWTError

from agents.master_agent import understand_goal, understand_command
from integrations.app_catalog import APP_CATALOG, APP_CATEGORIES
from integrations.command_tools import AVAILABLE_COMMAND_TOOLS, execute_app_command
from database.database import engine, Base, get_db
from database import models
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)
from schemas import UserRegister, UserLogin, UserResponse, GoalRequest, MasterCommandRequest, MasterAskRequest, GoogleDocumentCreate, GooglePresentationCreate
from integrations.google_workspace import (authorization_url, verify_oauth_state, exchange_code, encrypt_credentials, decrypt_credentials, google_profile, ensure_fresh_credentials, list_drive_files, create_google_doc, create_google_presentation)

app = FastAPI(
    title="INTENT API",
    description="Adaptive AI-powered workspace",
    version="1.0.0"
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/app", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

Base.metadata.create_all(bind=engine)

# Add the workspace JSON column to existing SQLite databases without deleting data.
if "workspace_data" not in {column["name"] for column in inspect(engine).get_columns("workspaces")}:
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE workspaces ADD COLUMN workspace_data TEXT"))

security = HTTPBearer()


@app.get("/apps")
def get_apps():
    """Return INTENT's application directory grouped by category."""
    return {
        "total": len(APP_CATALOG),
        "categories": APP_CATEGORIES,
        "applications": APP_CATALOG
    }


@app.get("/")
def home():
    return {
        "project": "INTENT",
        "status": "Backend is running"
    }


@app.post("/register", response_model=UserResponse)
def register(request: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter(
        or_(
            models.User.email == request.email,
            models.User.username == request.username
        )
    ).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="Email or username already registered")

    user = models.User(
        username=request.username,
        email=request.email,
        hashed_password=hash_password(request.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@app.post("/login")
def login(request: UserLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(
        models.User.email == request.email
    ).first()

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token({"sub": str(user.id)})

    return {
        "access_token": token,
        "token_type": "bearer"
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = db.query(models.User).filter(models.User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user


@app.get("/app-connections")
def get_app_connections(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Return the app directory with this user's saved access states."""
    saved_connections = db.query(models.AppConnection).filter(
        models.AppConnection.user_id == current_user.id
    ).all()
    saved_by_app_id = {item.app_id: item for item in saved_connections}

    applications = []
    for app_info in APP_CATALOG:
        saved = saved_by_app_id.get(app_info["id"])
        applications.append({
            **app_info,
            "connection_status": saved.status if saved else "not_connected",
            "connection_method": saved.connection_method if saved else None,
            "account_label": saved.account_label if saved else None
        })

    return {
        "total": len(applications),
        "applications": applications
    }


@app.post("/app-connections/{app_id}/manual")
def set_manual_app_access(
    app_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Record that the user intends to access this app manually.

    This does not sign in to the external app or create an API connection.
    """
    app_info = next((item for item in APP_CATALOG if item["id"] == app_id), None)
    if app_info is None:
        raise HTTPException(status_code=404, detail="Application not found")

    saved = db.query(models.AppConnection).filter(
        models.AppConnection.user_id == current_user.id,
        models.AppConnection.app_id == app_id
    ).first()

    if saved is None:
        saved = models.AppConnection(
            user_id=current_user.id,
            app_id=app_id,
            status="manual_only",
            connection_method="manual"
        )
        db.add(saved)
    else:
        saved.status = "manual_only"
        saved.connection_method = "manual"
        saved.account_label = None

    db.commit()
    db.refresh(saved)

    return {
        "app_id": app_id,
        "app_name": app_info["name"],
        "connection_status": saved.status,
        "connection_method": saved.connection_method,
        "message": "Manual access preference saved. This does not authenticate or connect your external account."
    }


@app.delete("/app-connections/{app_id}")
def remove_app_access_record(
    app_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Remove this user's saved registry record for an application."""
    saved = db.query(models.AppConnection).filter(
        models.AppConnection.user_id == current_user.id,
        models.AppConnection.app_id == app_id
    ).first()

    if saved is None:
        raise HTTPException(status_code=404, detail="No saved app access record found")

    db.delete(saved)
    db.commit()

    return {
        "app_id": app_id,
        "connection_status": "not_connected",
        "message": "Saved app access record removed."
    }




def get_google_connection(current_user: models.User, db: Session):
    connection = db.query(models.GoogleWorkspaceConnection).filter(
        models.GoogleWorkspaceConnection.user_id == current_user.id
    ).first()
    if not connection:
        raise HTTPException(status_code=409, detail="Connect Google Workspace first.")
    try:
        credentials = decrypt_credentials(connection.encrypted_credentials)
        fresh = ensure_fresh_credentials(credentials)
        connection.encrypted_credentials = encrypt_credentials(fresh)
        db.commit()
        return connection, fresh["access_token"]
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Google connection needs attention: {str(error)[:180]}")


@app.get("/integrations/google/connect")
def connect_google(current_user: models.User = Depends(get_current_user)):
    """Return Google's OAuth URL to the authenticated frontend."""
    try:
        return {"authorization_url": authorization_url(current_user.id)}
    except Exception as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.get("/integrations/google/callback")
def google_oauth_callback(code: str = None, state: str = None, error: str = None,
                          db: Session = Depends(get_db)):
    """Receive Google's OAuth callback and store encrypted credentials."""
    if error:
        return RedirectResponse("/app/?google=denied")
    if not code or not state:
        raise HTTPException(status_code=400, detail="Google OAuth callback is missing code or state.")
    try:
        user_id = verify_oauth_state(state)
        credentials = exchange_code(code)
        credentials["expires_at"] = int(__import__("time").time()) + int(credentials.get("expires_in", 3600))
        profile = google_profile(credentials["access_token"])
        existing = db.query(models.GoogleWorkspaceConnection).filter(
            models.GoogleWorkspaceConnection.user_id == user_id
        ).first()
        encrypted = encrypt_credentials(credentials)
        if existing:
            existing.encrypted_credentials = encrypted
            existing.account_email = profile.get("email")
            existing.created_at = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()
        else:
            db.add(models.GoogleWorkspaceConnection(
                user_id=user_id,
                account_email=profile.get("email"),
                encrypted_credentials=encrypted,
                created_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()
            ))
        db.commit()
        return RedirectResponse("/app/?google=connected")
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Google connection failed: {str(error)[:180]}")


@app.get("/integrations/google/status")
def google_connection_status(db: Session = Depends(get_db),
                             current_user: models.User = Depends(get_current_user)):
    connection = db.query(models.GoogleWorkspaceConnection).filter(
        models.GoogleWorkspaceConnection.user_id == current_user.id
    ).first()
    return {"connected": bool(connection),
            "account_email": connection.account_email if connection else None}


@app.delete("/integrations/google")
def disconnect_google(db: Session = Depends(get_db),
                      current_user: models.User = Depends(get_current_user)):
    connection = db.query(models.GoogleWorkspaceConnection).filter(
        models.GoogleWorkspaceConnection.user_id == current_user.id
    ).first()
    if connection:
        db.delete(connection)
        db.commit()
    return {"connected": False, "message": "Google credentials removed from INTENT."}


@app.get("/integrations/google/drive/files")
def google_drive_files(q: str = "", db: Session = Depends(get_db),
                       current_user: models.User = Depends(get_current_user)):
    _, access_token = get_google_connection(current_user, db)
    return list_drive_files(access_token, q)


@app.post("/integrations/google/docs")
def google_docs_create(request: GoogleDocumentCreate, db: Session = Depends(get_db),
                       current_user: models.User = Depends(get_current_user)):
    _, access_token = get_google_connection(current_user, db)
    return create_google_doc(access_token, request.title, request.content)


@app.post("/integrations/google/slides")
def google_slides_create(request: GooglePresentationCreate, db: Session = Depends(get_db),
                         current_user: models.User = Depends(get_current_user)):
    _, access_token = get_google_connection(current_user, db)
    return create_google_presentation(access_token, request.title)


@app.get("/me", response_model=UserResponse)
def get_profile(current_user: models.User = Depends(get_current_user)):
    return current_user


@app.post("/create-workspace")
def create_workspace(
    request: GoalRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    goal = request.goal.strip()

    if not goal:
        raise HTTPException(status_code=400, detail="Please enter a goal")

    saved_connections = db.query(models.AppConnection).filter(
        models.AppConnection.user_id == current_user.id
    ).all()
    user_app_connections = {
        item.app_id: {
            "status": item.status,
            "connection_method": item.connection_method
        }
        for item in saved_connections
    }

    result = understand_goal(goal, user_app_connections=user_app_connections)

    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])

    workspace = models.Workspace(
        title=goal[:80],
        goal=goal,
        owner_id=current_user.id,
        workspace_data=json.dumps(result, ensure_ascii=False)
    )

    db.add(workspace)
    db.commit()
    db.refresh(workspace)

    return {
        "workspace_id": workspace.id,
        "owner_id": workspace.owner_id,
        "result": result
    }


@app.get("/workspaces")
def get_workspaces(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    workspaces = db.query(models.Workspace).filter(
        models.Workspace.owner_id == current_user.id
    ).all()

    return [
        {
            "id": workspace.id,
            "title": workspace.title,
            "goal": workspace.goal,
            "workspace": json.loads(workspace.workspace_data) if workspace.workspace_data else None
        }
        for workspace in workspaces
    ]


@app.get("/master/tools")
def get_master_tools(current_user: models.User = Depends(get_current_user)):
    """List app actions the Master AI can actually execute right now."""
    return {"tools": AVAILABLE_COMMAND_TOOLS}


@app.post("/master/command")
def run_master_command(
    request: MasterCommandRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Run a supported app action through INTENT's Master AI command centre."""
    try:
        google_access_token = None
        if request.app_id in {"google-drive", "google-docs", "google-slides", "google-sheets"}:
            _, google_access_token = get_google_connection(current_user, db)
        result = execute_app_command(
            app_id=request.app_id,
            action=request.action,
            query=request.query,
            google_access_token=google_access_token
        )
        return {
            "status": "success",
            "message": "The app action completed using the access level declared by the selected integration.",
            "result": result
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"The app service could not complete the request: {str(error)[:180]}"
        )



@app.post("/master/ask")
def ask_master_agent(
    request: MasterAskRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Let GPT-OSS select and execute an available app tool from natural language."""
    route = understand_command(request.message)
    if "error" in route:
        raise HTTPException(status_code=502, detail=route["error"])

    try:
        google_access_token = None
        if route["app_id"] in {"google-drive", "google-docs", "google-slides", "google-sheets"}:
            _, google_access_token = get_google_connection(current_user, db)
        result = execute_app_command(
            app_id=route["app_id"],
            action=route["action"],
            query=route["query"],
            google_access_token=google_access_token
        )
        return {
            "status": "success",
            "selected_app": route["app_id"],
            "selected_action": route["action"],
            "reason": route["reason"],
            "model_provider": route["provider"],
            "model": route["model"],
            "access": result.get("access", "public_read_only"),
            "result": result
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"The selected app could not complete the request: {str(error)[:180]}"
        )
