import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB_PATH = Path(os.environ.get("ASSISTANT_DB_PATH", ROOT / ".demo/assistant.sqlite3")).resolve()
MODEL_CACHE = Path(os.environ.get("ASSISTANT_MODEL_CACHE", ROOT / ".demo/models")).resolve()
WEB_ORIGIN = os.environ.get("ASSISTANT_WEB_ORIGIN", "http://localhost:3000")
ENVIRONMENT = os.environ.get("ASSISTANT_ENVIRONMENT", "development").lower()
IS_PRODUCTION = ENVIRONMENT == "production"
DEMO_PASSWORD = os.environ.get("ASSISTANT_DEMO_PASSWORD", "demo123")
REDIS_URL = os.environ.get("ASSISTANT_REDIS_URL", "").strip()
MAX_AGENT_STEPS = int(os.environ.get("ASSISTANT_MAX_AGENT_STEPS", "6"))
LOGIN_LIMIT = int(os.environ.get("ASSISTANT_LOGIN_LIMIT", "60"))
LOGIN_WINDOW_SECONDS = int(os.environ.get("ASSISTANT_LOGIN_WINDOW_SECONDS", "60"))
SESSION_TTL_SECONDS = int(os.environ.get("ASSISTANT_SESSION_TTL_SECONDS", "28800"))
APPROVAL_TTL_SECONDS = int(os.environ.get("ASSISTANT_APPROVAL_TTL_SECONDS", "900"))


def demo_auth_enabled() -> bool:
    if os.environ.get("ASSISTANT_ENVIRONMENT", ENVIRONMENT).lower() == "production":
        return False
    return os.environ.get("ASSISTANT_DEMO_AUTH", "true").lower() != "false"


def demo_password() -> str:
    return os.environ.get("ASSISTANT_DEMO_PASSWORD", DEMO_PASSWORD)


def redis_url() -> str:
    return os.environ.get("ASSISTANT_REDIS_URL", REDIS_URL).strip()


def validate_settings(env=None):
    source = os.environ if env is None else env
    environment = source.get("ASSISTANT_ENVIRONMENT", ENVIRONMENT).lower()
    is_prod = environment == "production"
    web_origin = source.get("ASSISTANT_WEB_ORIGIN", WEB_ORIGIN)
    max_steps = int(source.get("ASSISTANT_MAX_AGENT_STEPS", str(MAX_AGENT_STEPS)))
    login_limit = int(source.get("ASSISTANT_LOGIN_LIMIT", str(LOGIN_LIMIT)))
    login_window = int(source.get("ASSISTANT_LOGIN_WINDOW_SECONDS", str(LOGIN_WINDOW_SECONDS)))
    session_ttl = int(source.get("ASSISTANT_SESSION_TTL_SECONDS", str(SESSION_TTL_SECONDS)))
    approval_ttl = int(source.get("ASSISTANT_APPROVAL_TTL_SECONDS", str(APPROVAL_TTL_SECONDS)))

    if max_steps < 1 or login_limit < 1 or login_window < 1:
        raise RuntimeError("Agent và login limits phải lớn hơn 0.")
    if session_ttl < 1 or approval_ttl < 1:
        raise RuntimeError("Session và approval TTL phải lớn hơn 0.")
    if is_prod:
        if web_origin.startswith("http://localhost"):
            raise RuntimeError("Production phải cấu hình ASSISTANT_WEB_ORIGIN.")
        if not source.get("ASSISTANT_MCP_SECRET"):
            raise RuntimeError("Production phải cấu hình ASSISTANT_MCP_SECRET.")
        if not source.get("ASSISTANT_POSTGRES_URL"):
            raise RuntimeError("Production phải cấu hình ASSISTANT_POSTGRES_URL.")
        if not source.get("ASSISTANT_AUTH_SECRET"):
            raise RuntimeError("Production phải cấu hình ASSISTANT_AUTH_SECRET.")
        if source.get("ASSISTANT_DEMO_AUTH", "").lower() == "true":
            raise RuntimeError("Demo authentication không được bật ở production.")
        if len(source["ASSISTANT_MCP_SECRET"]) < 32 or len(source["ASSISTANT_AUTH_SECRET"]) < 32:
            raise RuntimeError("Production secrets cần tối thiểu 32 ký tự.")
    return True

def auth_secret():
    secret = os.environ.get("ASSISTANT_AUTH_SECRET")
    if secret:
        return secret.encode()
    if IS_PRODUCTION:
        validate_settings()
    from src.assistant.security.secrets import MCP_SECRET
    return MCP_SECRET


validate_settings()
