from fastapi.responses import JSONResponse


async def rate_limit(request, call_next):
    if request.url.path == "/api/v1/users/login":
        client_host = request.client.host if request.client else "unknown"
        if not request.app.state.rate_limiter.allow(f"login:{client_host}"):
            return JSONResponse({"detail": "Thử đăng nhập lại sau một phút."}, status_code=429)
    return await call_next(request)
