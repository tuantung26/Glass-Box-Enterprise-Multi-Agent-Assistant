import time
import unittest
from unittest.mock import patch

from src.assistant.security import auth
from src.assistant.security.auth import (
    ACCESS_TTL_SECONDS,
    AuthManager,
    MemoryAuthStore,
    RefreshSession,
    REFRESH_TTL_SECONDS,
    session_id_from_access,
)


class AuthLifecycleTest(unittest.TestCase):
    def setUp(self):
        self.manager = AuthManager(MemoryAuthStore())

    def test_login_issues_jwt_pair_with_session_id(self):
        result = self.manager.login("mai", "demo123")
        self.assertIsNotNone(result)
        access, refresh, user, session_id = result
        self.assertEqual(user.id, "mai")
        self.assertTrue(access.count(".") == 2)
        self.assertTrue(len(refresh) > 32)
        self.assertTrue(len(session_id) > 0)
        self.assertEqual(session_id_from_access(access), session_id)

    def test_login_rejects_wrong_password(self):
        self.assertIsNone(self.manager.login("mai", "wrong"))
        self.assertIsNone(self.manager.login("ghost", "demo123"))

    def test_validate_access_roundtrip(self):
        access, _, user, _ = self.manager.login("mai", "demo123")
        resolved = self.manager.validate_access(access)
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.id, "mai")
        self.assertEqual(resolved.tenant, "acme")

    def test_tampered_token_is_rejected(self):
        access, _, _, _ = self.manager.login("mai", "demo123")
        tampered = access[:-3] + ("aaa" if not access.endswith("aaa") else "bbb")
        self.assertIsNone(self.manager.validate_access(tampered))

    def test_expired_access_token_is_rejected(self):
        access, _, _, _ = self.manager.login("mai", "demo123")
        with patch.object(auth, "time") as clock:
            clock.time.return_value = time.time() + ACCESS_TTL_SECONDS * 10
            result = self.manager.validate_access(access)
        self.assertIsNone(result)

    def test_access_requires_active_store_entry(self):
        access, _, _, _ = self.manager.login("mai", "demo123")
        self.manager.store.revoke_access(access)
        self.assertIsNone(self.manager.validate_access(access))

    def test_refresh_rotates_and_replays_old_pair(self):
        access, refresh, _, session_id = self.manager.login("mai", "demo123")
        rotated = self.manager.refresh(refresh, session_id)
        self.assertIsNotNone(rotated)
        new_access, new_refresh, user, new_session_id = rotated
        self.assertEqual(user.id, "mai")
        self.assertNotEqual(new_session_id, session_id)
        # Old refresh token was revoked during rotation: replay is rejected.
        self.assertIsNone(self.manager.refresh(refresh, session_id))
        # Old access token is revoked too.
        self.assertIsNone(self.manager.validate_access(access))
        self.assertIsNotNone(self.manager.validate_access(new_access))

    def test_refresh_rejects_wrong_token_for_session(self):
        _, refresh, _, session_id = self.manager.login("mai", "demo123")
        self.assertIsNone(self.manager.refresh("forged-token", session_id))

    def test_refresh_after_logout_is_rejected(self):
        access, refresh, _, session_id = self.manager.login("mai", "demo123")
        self.manager.revoke(access, session_id)
        self.assertIsNone(self.manager.validate_access(access))
        self.assertIsNone(self.manager.refresh(refresh, session_id))

    def test_refresh_session_expiry(self):
        access, refresh, _, session_id = self.manager.login("mai", "demo123")
        with patch.object(auth, "time") as clock:
            clock.time.return_value = time.time() + REFRESH_TTL_SECONDS * 10
            result = self.manager.refresh(refresh, session_id)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()