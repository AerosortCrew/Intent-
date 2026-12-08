

import json

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import or_, inspect, text
from jose import JWTError

from agents.master_agent import understand_goal
from integrations.app_catalog import APP_CATALOG, APP_CATEGORIES
from database.database import engine, Base, get_db
from database import models
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)
from schemas import UserRegister, UserLogin, UserResponse, GoalRequest

app = FastAPI(
    title="INTENT API",
    description="Adaptive AI-powered workspace",
    version="1.0.0"
)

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

    result = understand_goal(goal)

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
