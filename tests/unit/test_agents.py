import unittest

from src.assistant.agents.email.agent import agent as email
from src.assistant.agents.hr.agent import agent as hr
from src.assistant.agents.it.agent import agent as it


class AgentTest(unittest.TestCase):
    def test_hr_plans_two_tool_calls(self):
        calls = hr.plan("Tôi còn bao nhiêu ngày phép và chính sách nghỉ phép thế nào?")
        self.assertEqual([call["name"] for call in calls], ["get_leave_balance", "get_leave_policy"])

    def test_hr_plans_colleagues_and_formats_profile_without_role(self):
        calls = hr.plan("Danh bạ đồng nghiệp cùng phòng ban")
        self.assertEqual([call["name"] for call in calls], ["search_colleagues"])
        profile_reply = hr.reply([{
            "employee_id": "E1001", "name": "Mai", "title": "HR Manager",
            "department": "HR", "manager": "GĐ Nhân sự", "hired_on": "2019-04-01", "tenant": "acme",
        }])
        self.assertIn("HR Manager", profile_reply)
        self.assertIn("ACME", profile_reply)
        peers_reply = hr.reply([{"colleagues": [{"name": "Chi", "title": "Recruiter", "department": "HR"}]}])
        self.assertIn("Chi", peers_reply)

    def test_it_passes_query_to_knowledge_search(self):
        call = it.plan("Không nhận được mã MFA thì làm sao?")[0]
        self.assertEqual(call["name"], "search_it_knowledge")
        self.assertIn("MFA", call["arguments"]["query"])

    def test_email_body_cannot_change_requested_operation(self):
        call = email.plan("Soạn email: Nhắc cả nhóm tạo lịch")[0]
        self.assertEqual(call["name"], "draft_email")
        self.assertIn("tạo lịch", call["arguments"]["body"])
