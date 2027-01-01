"""JWT access tokens and rotating refresh sessions.

The demo uses an in-memory store. Production can inject RedisAuthStore with
an existing redis-py client; no identity or authorization decision is trusted
from token claims alone beyond the signed identity and session lookup.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass
from typing import Any

from src.assistant.config.settings import (
    SESSION_TTL_SECONDS,
    auth_secret,
    demo_auth_enabled,
    demo_password,
    redis_url,
)
from src.assistant.security.rbac import User, USERS

ACCESS_TTL_SECONDS = int(os.environ.get("ASSISTANT_ACCESS_TOKEN_TTL_SECONDS", "3600"))
REFRESH_TTL_SECONDS = int(os.environ.get("ASSISTANT_REFRESH_TOKEN_TTL_SECONDS", "604800"))


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _sign(value: str) -> str:
    secret = auth_secret()
    if isinstance(secret, str):
        secret = secret.encode()
    return _b64(hmac.new(secret, value.encode(), hashlib.sha256).digest())


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _jwt(user: User, session_id: str) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64(json.dumps({
        "sub": user.id, "sid": session_id, "tenant": user.tenant,
        "role": user.role, "iat": int(time.time()),
        "exp": int(time.time()) + ACCESS_TTL_SECONDS,
    }, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}"
    return f"{signing_input}.{_sign(signing_input)}"


@dataclass(frozen=True)
class RefreshSession:
    user_id: str
    refresh_hash: str
    expires_at: float
    access_hash: str = ""
    revoked: bool = False


class MemoryAuthStore:
    def __init__(self):
        self._sessions: dict[str, RefreshSession] = {}
        self._access: dict[str, float] = {}

    def put_refresh(self, session_id: str, session: RefreshSession) -> None:
        self._sessions[session_id] = session

    def get_refresh(self, session_id: str) -> RefreshSession | None:
        session = self._sessions.get(session_id)
        if session is None or session.revoked or session.expires_at <= time.time():
            return None
        return session

    def revoke_refresh(self, session_id: str) -> None:
        session = self._sessions.get(session_id)
        if session:
            self._sessions[session_id] = RefreshSession(
                session.user_id, session.refresh_hash, session.expires_at,
                session.access_hash, True
            )

    def put_access(self, token: str, expires_at: float) -> None:
        self._access[_hash(token)] = expires_at

    def revoke_access(self, token: str) -> None:
        self._access.pop(_hash(token), None)

    def revoke_access_hash(self, access_hash: str) -> None:
        self._access.pop(access_hash, None)

    def access_is_active(self, token: str) -> bool:
        expiry = self._access.get(_hash(token))
        if expiry is None:
            return False
        if expiry <= time.time():
            self._access.pop(_hash(token), None)
            return False
        return True


class RedisAuthStore:
    """Redis implementation; pass a configured redis.Redis instance."""
    def __init__(self, client):
        self.client = client

    def put_refresh(self, session_id: str, session: RefreshSession) -> None:
        self.client.hset(f"assistant:refresh:{session_id}", mapping={
            "user_id": session.user_id,
            "refresh_hash": session.refresh_hash,
            "expires_at": str(session.expires_at),
            "access_hash": session.access_hash,
            "revoked": "1" if session.revoked else "0",
        })
        self.client.expire(f"assistant:refresh:{session_id}", REFRESH_TTL_SECONDS)

    def get_refresh(self, session_id: str) -> RefreshSession | None:
        data = self.client.hgetall(f"assistant:refresh:{session_id}")
        if not data:
            return None
        decoded = {
            (k.decode() if isinstance(k, bytes) else k): (v.decode() if isinstance(v, bytes) else v)
            for k, v in data.items()
        }
        session = RefreshSession(
            user_id=decoded["user_id"],
            refresh_hash=decoded["refresh_hash"],
            expires_at=float(decoded["expires_at"]),
            access_hash=decoded.get("access_hash", ""),
            revoked=decoded.get("revoked", "0") == "1",
        )
        return None if session.revoked or session.expires_at <= time.time() else session

    def revoke_refresh(self, session_id: str) -> None:
        self.client.hset(f"assistant:refresh:{session_id}", "revoked", "1")

    def put_access(self, token: str, expires_at: float) -> None:
        self.client.setex(f"assistant:access:{_hash(token)}", max(1, int(expires_at - time.time())), "1")

    def revoke_access(self, token: str) -> None:
        self.client.delete(f"assistant:access:{_hash(token)}")

    def revoke_access_hash(self, access_hash: str) -> None:
        self.client.delete(f"assistant:access:{access_hash}")

    def access_is_active(self, token: str) -> bool:
        return bool(self.client.exists(f"assistant:access:{_hash(token)}"))


class AuthManager:
    def __init__(self, store: MemoryAuthStore | RedisAuthStore | None = None):
        self.store = store or MemoryAuthStore()

    def login(self, username: str, password: str) -> tuple[str, str, User, str] | None:
        if not demo_auth_enabled():
            return None
        user = USERS.get(username)
        if user is None or not hmac.compare_digest(password.encode(), demo_password().encode()):
            return None
        return self._issue(user)

    def _issue(self, user: User) -> tuple[str, str, User, str]:
        session_id = secrets.token_urlsafe(18)
        refresh = secrets.token_urlsafe(48)
        access = _jwt(user, session_id)
        self.store.put_refresh(session_id, RefreshSession(
            user.id, _hash(refresh), time.time() + REFRESH_TTL_SECONDS, _hash(access)
        ))
        self.store.put_access(access, time.time() + ACCESS_TTL_SECONDS)
        return access, refresh, user, session_id

    def validate_access(self, token: str) -> User | None:
        try:
            header, payload, signature = token.split(".", 2)
            signing_input = f"{header}.{payload}"
            if not hmac.compare_digest(signature, _sign(signing_input)):
                return None
            claims = json.loads(_unb64(payload))
            if claims.get("exp", 0) <= time.time() or not self.store.access_is_active(token):
                return None
            user = USERS.get(claims.get("sub"))
            return user if user and user.tenant == claims.get("tenant") else None
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            return None

    def refresh(self, refresh_token: str, session_id: str) -> tuple[str, str, User, str] | None:
        session = self.store.get_refresh(session_id)
        if session is None or not hmac.compare_digest(session.refresh_hash, _hash(refresh_token)):
            return None
        user = USERS.get(session.user_id)
        if user is None:
            return None
        # Rotation revokes the old refresh AND its bound access token, so a
        # replayed pair is useless even before its TTL expires.
        self.store.revoke_refresh(session_id)
        if session.access_hash:
            self.store.revoke_access_hash(session.access_hash)
        return self._issue(user)

    def revoke(self, access_token: str, session_id: str | None = None) -> None:
        self.store.revoke_access(access_token)
        if session_id:
            self.store.revoke_refresh(session_id)


def session_id_from_access(token: str) -> str | None:
    try:
        _, payload, _ = token.split(".", 2)
        return json.loads(_unb64(payload)).get("sid")
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


def create_auth_manager() -> AuthManager:
    url = redis_url()
    if url:
        import redis

        return AuthManager(RedisAuthStore(redis.Redis.from_url(url)))
    return AuthManager(MemoryAuthStore())
