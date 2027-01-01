from fastapi import APIRouter, HTTPException, Request

from apps.api.dependencies import Credentials, CurrentUser
from apps.api.schemas.chat import Login
from src.assistant.security.auth import session_id_from_access

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/login")
def login(body: Login, request: Request):
    result = request.app.state.auth.login(body.username, body.password)
    if result is None:
        raise HTTPException(401, "Tài khoản hoặc mật khẩu không đúng.")
    access, refresh, user, session_id = result
    return {"token": access, "refresh_token": refresh, "session_id": session_id, "user": user}


@router.post("/refresh")
def refresh(request: Request):
    """Rotate an access/refresh pair. The caller must prove possession of both."""
    refresh_token = request.headers.get("X-Refresh-Token", "")
    session_id = request.headers.get("X-Session-Id", "")
    result = request.app.state.auth.refresh(refresh_token, session_id)
    if result is None:
        raise HTTPException(401, "Refresh token không hợp lệ hoặc đã bị thu hồi.")
    access, refresh, user, session_id = result
    return {"token": access, "refresh_token": refresh, "session_id": session_id, "user": user}


@router.get("/me")
def me(user: CurrentUser):
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, credentials: Credentials):
    if credentials:
        session_id = session_id_from_access(credentials.credentials)
        request.app.state.auth.revoke(credentials.credentials, session_id)
        # Legacy demo session compatibility
        request.app.state.sessions.pop(credentials.credentials, None)
