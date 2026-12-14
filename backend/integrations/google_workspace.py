"""Google Workspace OAuth and API helpers for INTENT.

Tokens are encrypted at rest with INTENT_TOKEN_ENCRYPTION_KEY.
Only request the minimum file scope plus Docs/Slides creation scopes.
"""
import json
import os
import time
import urllib.parse
import urllib.request
import urllib.error

from cryptography.fernet import Fernet, InvalidToken
from jose import jwt, JWTError
from fastapi import HTTPException

from config import SECRET_KEY

GOOGLE_SCOPES = [
    "openid",
    "email",
    "https://www.googleapis.com/auth/drive.file",
]


def _fernet():
    key = os.getenv("INTENT_TOKEN_ENCRYPTION_KEY")
    if not key:
        raise RuntimeError("INTENT_TOKEN_ENCRYPTION_KEY is not configured")
    try:
        return Fernet(key.encode("utf-8"))
    except Exception as error:
        raise RuntimeError("INTENT_TOKEN_ENCRYPTION_KEY must be a valid Fernet key") from error


def encrypt_credentials(credentials: dict) -> str:
    return _fernet().encrypt(json.dumps(credentials).encode("utf-8")).decode("utf-8")


def decrypt_credentials(value: str) -> dict:
    try:
        return json.loads(_fernet().decrypt(value.encode("utf-8")).decode("utf-8"))
    except (InvalidToken, ValueError, json.JSONDecodeError) as error:
        raise RuntimeError("Stored Google credentials could not be decrypted") from error


def create_oauth_state(user_id: int) -> str:
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": str(user_id),
        "purpose": "google_workspace_oauth",
        "iat": now,
        "exp": now + timedelta(minutes=10),
    }, SECRET_KEY, algorithm="HS256")


def verify_oauth_state(state: str) -> int:
    try:
        payload = jwt.decode(state, SECRET_KEY, algorithms=["HS256"])
        if payload.get("purpose") != "google_workspace_oauth":
            raise ValueError("Invalid OAuth state purpose")
        return int(payload["sub"])
    except (JWTError, TypeError, ValueError, KeyError) as error:
        raise ValueError("Google authorisation state is invalid or expired") from error


def authorization_url(user_id: int) -> str:
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    if not client_id or not redirect_uri:
        raise RuntimeError("GOOGLE_CLIENT_ID and GOOGLE_REDIRECT_URI must be configured")
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": create_oauth_state(user_id),
    }
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)


def _post_form(url: str, data: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(data).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Google OAuth returned HTTP {error.code}: {details[:250]}") from error
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Google OAuth request failed: {error}") from error


def exchange_code(code: str) -> dict:
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    if not all([client_id, client_secret, redirect_uri]):
        raise RuntimeError("Google OAuth client settings are incomplete")
    result = _post_form("https://oauth2.googleapis.com/token", {
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    })
    if not result.get("access_token"):
        raise RuntimeError("Google did not return an access token")
    return result


def _google_get(url: str, access_token: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Google API returned HTTP {error.code}: {details[:250]}") from error
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Google API request failed: {error}") from error


def _google_post(url: str, access_token: str, body: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Google API returned HTTP {error.code}: {details[:250]}") from error
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Google API request failed: {error}") from error


def refresh_credentials(credentials: dict) -> dict:
    refresh_token = credentials.get("refresh_token")
    if not refresh_token:
        raise RuntimeError("Google connection expired. Disconnect and connect Google again.")
    result = _post_form("https://oauth2.googleapis.com/token", {
        "client_id": os.getenv("GOOGLE_CLIENT_ID", ""),
        "client_secret": os.getenv("GOOGLE_CLIENT_SECRET", ""),
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    })
    credentials.update(result)
    credentials["refresh_token"] = refresh_token
    credentials["expires_at"] = int(time.time()) + int(result.get("expires_in", 3600))
    return credentials


def ensure_fresh_credentials(credentials: dict) -> dict:
    if int(credentials.get("expires_at", 0)) <= int(time.time()) + 60:
        return refresh_credentials(credentials)
    return credentials


def google_profile(access_token: str) -> dict:
    return _google_get("https://www.googleapis.com/oauth2/v2/userinfo", access_token)


def list_drive_files(access_token: str, query: str = "") -> dict:
    params = {
        "pageSize": "20",
        "orderBy": "modifiedTime desc",
        "fields": "files(id,name,mimeType,webViewLink,modifiedTime)",
        "q": "trashed = false",
    }
    if query.strip():
        escaped = query.replace("\\", "\\\\").replace("'", "\\'")
        params["q"] += f" and name contains '{escaped}'"
    url = "https://www.googleapis.com/drive/v3/files?" + urllib.parse.urlencode(params)
    return _google_get(url, access_token)


def create_google_doc(access_token: str, title: str, content: str) -> dict:
    doc = _google_post("https://docs.googleapis.com/v1/documents", access_token, {"title": title})
    doc_id = doc["documentId"]
    if content:
        _google_post(
            f"https://docs.googleapis.com/v1/documents/{doc_id}:batchUpdate",
            access_token,
            {"requests": [{"insertText": {"location": {"index": 1}, "text": content}}]},
        )
    return {"documentId": doc_id, "title": doc.get("title", title),
            "url": f"https://docs.google.com/document/d/{doc_id}/edit"}


def create_google_presentation(access_token: str, title: str) -> dict:
    result = _google_post(
        "https://slides.googleapis.com/v1/presentations",
        access_token,
        {"title": title},
    )
    presentation_id = result["presentationId"]
    return {"presentationId": presentation_id, "title": result.get("title", title),
            "url": f"https://docs.google.com/presentation/d/{presentation_id}/edit"}



def create_google_spreadsheet(access_token: str, title: str, rows=None) -> dict:
    """Create a spreadsheet and optionally populate its first sheet with rows."""
    result = _google_post(
        "https://sheets.googleapis.com/v4/spreadsheets",
        access_token,
        {"properties": {"title": title}},
    )
    spreadsheet_id = result["spreadsheetId"]
    if rows:
        if not isinstance(rows, list) or any(not isinstance(row, list) for row in rows):
            raise ValueError("Spreadsheet rows must be a list of row lists.")
        _google_post(
            f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/A1:append?valueInputOption=USER_ENTERED&insertDataOption=INSERT_ROWS",
            access_token,
            {"values": rows},
        )
    return {
        "spreadsheetId": spreadsheet_id,
        "title": (result.get("properties") or {}).get("title", title),
        "url": f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit",
    }
