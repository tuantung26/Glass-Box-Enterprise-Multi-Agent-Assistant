import unittest
from unittest.mock import patch

from src.assistant.security.rate_limit import MemoryRateLimiter
from tests.conftest import api_client, ask, login, new_thread


class StudioAndAuthFlowTest(unittest.TestCase):
    def test_jwt_refresh_rotation_logout_and_health_headers(self):
        with api_client() as client:
            live = client.get("/api/v1/health/live")
            ready = client.get("/api/v1/health/ready")
            self.assertEqual(live.status_code, 200)
            self.assertEqual(ready.status_code, 200)
            self.assertTrue(ready.headers.get("X-Request-ID"))

            res = client.post("/api/v1/users/login", json={"username": "mai", "password": "demo123"})
            self.assertEqual(res.status_code, 200)
            data = res.json()
            access = data["token"]
            refresh = data["refresh_token"]
            session_id = data["session_id"]

            rotated = client.post(
                "/api/v1/users/refresh",
                headers={"X-Refresh-Token": refresh, "X-Session-Id": session_id},
            )
            self.assertEqual(rotated.status_code, 200)
            new_data = rotated.json()

            # Old access token and old refresh token are both revoked after rotation.
            self.assertEqual(client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {access}"}).status_code, 401)
            self.assertEqual(
                client.post("/api/v1/users/refresh", headers={"X-Refresh-Token": refresh, "X-Session-Id": session_id}).status_code,
                401,
            )
            self.assertEqual(
                client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {new_data['token']}"}).status_code,
                200,
            )

            # Logout revokes the active session.
            self.assertEqual(
                client.post("/api/v1/users/logout", headers={"Authorization": f"Bearer {new_data['token']}"}).status_code,
                204,
            )
            self.assertEqual(
                client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {new_data['token']}"}).status_code,
                401,
            )

    def test_login_rate_limit_blocks_excess_requests(self):
        with patch("apps.api.main.create_rate_limiter", return_value=MemoryRateLimiter(limit=2, window_seconds=60)):
            with api_client() as client:
                self.assertEqual(client.post("/api/v1/users/login", json={"username": "mai", "password": "wrong"}).status_code, 401)
                self.assertEqual(client.post("/api/v1/users/login", json={"username": "mai", "password": "wrong"}).status_code, 401)
                self.assertEqual(client.post("/api/v1/users/login", json={"username": "mai", "password": "wrong"}).status_code, 429)

    def test_glassbox_trace_hr_profile_colleagues_and_it_mfa(self):
        with api_client() as client:
            headers = login(client, "mai")
            thread = new_thread(client, headers)

            events = ask(client, headers, thread, "Hồ sơ nhân viên của tôi")
            self.assertIn("HR Manager", events[-1][1]["text"])
            trace_kinds = [data["kind"] for event, data in events if event == "trace"]
            self.assertIn("context", trace_kinds)
            self.assertIn("routing", trace_kinds)
            self.assertIn("gate", trace_kinds)
            self.assertIn("tool", trace_kinds)

            colleagues = ask(client, headers, thread, "Danh bạ đồng nghiệp cùng phòng ban")
            self.assertIn("Chi", colleagues[-1][1]["text"])

            mfa = ask(client, headers, thread, "Không nhận được mã MFA thì làm sao?")
            self.assertIn("MFA", mfa[-1][1]["text"])

            history = client.get(f"/api/v1/conversations/{thread}", headers=headers).json()
            self.assertTrue(len(history["trace"]) > 0)

    def test_role_perspective_simulator_and_overview(self):
        with api_client() as client:
            headers = login(client, "an")
            overview = client.get("/api/v1/studio/overview", headers=headers)
            self.assertEqual(overview.status_code, 200)
            self.assertEqual(overview.json()["user"]["id"], "an")
            self.assertEqual(overview.json()["backends"]["auth_store"], "memory")

            sim = client.post(
                "/api/v1/studio/simulate",
                headers=headers,
                json={"message": "Xem báo cáo hoạt động"},
            )
            self.assertEqual(sim.status_code, 200)
            body = sim.json()
            self.assertEqual(body["routed_agents"], ["data"])
            outcomes = {
                item["user"]["id"]: item["steps"][0]["outcome"]
                for item in body["perspectives"]
            }
            self.assertEqual(outcomes, {"mai": "allowed", "an": "denied", "linh": "denied"})

            email_sim = client.post(
                "/api/v1/studio/simulate",
                headers=headers,
                json={"message": "Gửi email: Cập nhật tiến độ"},
            ).json()
            email_outcomes = {
                item["user"]["id"]: item["steps"][0]["outcome"]
                for item in email_sim["perspectives"]
            }
            self.assertEqual(email_outcomes, {"mai": "approval_required", "an": "denied", "linh": "denied"})


if __name__ == "__main__":
    unittest.main()
