from fastapi import HTTPException, Request
from fastapi.security import HTTPBearer

from src.assistant.services.user import session_user

bearer = HTTPBearer(auto_error=False)


async def authenticated_user(request: Request):
    credentials = await bearer(request)
    token = credentials.credentials if credentials else None
    if token:
        user = request.app.state.auth.validate_access(token)
        if user is not None:
            return user
        # Legacy demo sessions (local tools and scripts) still resolve here.
        user = session_user(request.app.state.sessions, token)
        if user is not None:
            return user
    raise HTTPException(401, "Hãy đăng nhập lại.", headers={"WWW-Authenticate": "Bearer"})
