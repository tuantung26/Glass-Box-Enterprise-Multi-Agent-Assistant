import unittest
from unittest.mock import patch

from src.assistant.config.settings import validate_settings
from src.assistant.security.approval import is_valid_approval, request_approval
from src.assistant.security.auth import AuthManager, RedisAuthStore
from src.assistant.security.rate_limit import MemoryRateLimiter, RedisRateLimiter
from src.assistant.services.user import demo_login, session_user


class _FakeRedis:
    def __init__(self):
        self.hashes = {}
        self.keys = {}

    def hset(self, key, field=None, value=None, mapping=None):
        bucket = self.hashes.setdefault(key, {})
        if mapping:
            for k, v in mapping.items():
                bucket[k.encode()] = str(v).encode()
        elif field is not None:
            bucket[field.encode()] = str(value).encode()

    def hgetall(self, key):
        return dict(self.hashes.get(key, {}))

    def expire(self, key, seconds):
        return True

    def setex(self, key, seconds, value):
        self.keys[key] = str(value).encode()

    def delete(self, key):
        self.keys.pop(key, None)

    def exists(self, key):
        return 1 if key in self.keys else 0

    def incr(self, key):
        val = int(self.keys.get(key, b"0").decode()) + 1
        self.keys[key] = str(val).encode()
        return val


class SecurityLifecycleTest(unittest.TestCase):
    def test_session_expires_and_is_removed(self):
        sessions = {}
        with patch("src.assistant.services.user.SESSION_TTL_SECONDS", 1):
            token, user = demo_login(sessions, "mai", "demo123")
        self.assertIs(session_user(sessions, token), user)
        sessions[token] = type(sessions[token])(user, 0)
        self.assertIsNone(session_user(sessions, token))
        self.assertNotIn(token, sessions)

    def test_approval_is_bound_to_exact_payload(self):
        call = {"name": "send_email", "arguments": {"body": "approved"}}
        pending = request_approval("email", call, "Send demo email")
        self.assertTrue(is_valid_approval(pending, "email", call))
        changed = {"name": "send_email", "arguments": {"body": "changed"}}
        self.assertFalse(is_valid_approval(pending, "email", changed))
        self.assertFalse(is_valid_approval(pending, "it", call))

    def test_expired_approval_is_rejected(self):
        call = {"name": "create_ticket", "arguments": {"description": "VPN"}}
        pending = request_approval("it", call, "Create ticket")
        pending["expires_at"] = 0
        self.assertFalse(is_valid_approval(pending, "it", call))

    def test_production_settings_reject_unsafe_defaults_and_accept_valid_config(self):
        unsafe = {
            "ASSISTANT_ENVIRONMENT": "production",
            "ASSISTANT_WEB_ORIGIN": "http://localhost:3000",
        }
        with self.assertRaises(RuntimeError):
            validate_settings(unsafe)

        short_secret = {
            "ASSISTANT_ENVIRONMENT": "production",
            "ASSISTANT_WEB_ORIGIN": "https://assistant.acme.example",
            "ASSISTANT_POSTGRES_URL": "postgresql://u:p@db/assistant",
            "ASSISTANT_MCP_SECRET": "too-short",
            "ASSISTANT_AUTH_SECRET": "x" * 32,
        }
        with self.assertRaises(RuntimeError):
            validate_settings(short_secret)

        valid = {
            "ASSISTANT_ENVIRONMENT": "production",
            "ASSISTANT_WEB_ORIGIN": "https://assistant.acme.example",
            "ASSISTANT_POSTGRES_URL": "postgresql://u:p@db/assistant",
            "ASSISTANT_MCP_SECRET": "m" * 32,
            "ASSISTANT_AUTH_SECRET": "a" * 32,
            "ASSISTANT_DEMO_AUTH": "false",
        }
        self.assertTrue(validate_settings(valid))

    def test_redis_auth_store_roundtrip_and_rotation(self):
        manager = AuthManager(RedisAuthStore(_FakeRedis()))
        access, refresh, user, session_id = manager.login("mai", "demo123")
        self.assertEqual(user.id, "mai")
        self.assertIsNotNone(manager.validate_access(access))
        rotated = manager.refresh(refresh, session_id)
        self.assertIsNotNone(rotated)
        new_access, _, _, _ = rotated
        self.assertIsNone(manager.validate_access(access))
        self.assertIsNotNone(manager.validate_access(new_access))

    def test_memory_and_redis_rate_limiters_enforce_bounds(self):
        mem = MemoryRateLimiter(limit=2, window_seconds=60)
        self.assertTrue(mem.allow("login:127.0.0.1"))
        self.assertTrue(mem.allow("login:127.0.0.1"))
        self.assertFalse(mem.allow("login:127.0.0.1"))

        red = RedisRateLimiter(_FakeRedis(), limit=2, window_seconds=60)
        self.assertTrue(red.allow("login:127.0.0.1"))
        self.assertTrue(red.allow("login:127.0.0.1"))
        self.assertFalse(red.allow("login:127.0.0.1"))


if __name__ == "__main__":
    unittest.main()
