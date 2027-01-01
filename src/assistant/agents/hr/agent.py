from src.assistant.agents.base import Agent, call
from src.assistant.rag.embeddings import normalize

from .tools import TOOLS


def plan(message):
    text = normalize(message)
    if "dong nghiep" in text or "danh ba" in text or "colleague" in text:
        return [call("search_colleagues")]
    if "ho so" in text or "thong tin nhan vien" in text:
        return [call("get_employee_profile")]
    requests = []
    policy = "chinh sach" in text or "quy dinh" in text
    if not policy or "con bao nhieu" in text or "so du" in text:
        requests.append(call("get_leave_balance"))
    if policy:
        requests.append(call("get_leave_policy"))
    return requests


def reply(results):
    lines = []
    for result in results:
        if "colleagues" in result:
            peers = result["colleagues"]
            if not peers:
                lines.append("Hiện chưa có đồng nghiệp nào khác trong phòng ban của bạn.")
            else:
                colleagues = ", ".join(
                    f"{item['name']} ({item['title']} · {item['department']})"
                    for item in peers
                )
                lines.append(f"Đồng nghiệp cùng phòng ban: {colleagues}.")
        elif "remaining" in result:
            lines.append(
                f"Bạn còn {result['remaining']} ngày phép "
                f"(đã dùng {result['used']}/{result['entitled']})."
            )
        elif "days" in result:
            lines.append(f"Bạn còn {result['days']} ngày phép.")
        elif "policy" in result:
            lines.append(result["policy"])
        else:
            title = result.get("title") or result.get("role", "")
            dept = result.get("department", "")
            manager = result.get("manager", "")
            parts = [result["name"], title, dept, result["tenant"].upper()]
            detail = " · ".join(part for part in parts if part)
            if manager:
                detail += f" (Quản lý: {manager})"
            lines.append(detail)
    return "\n".join(lines)


agent = Agent(TOOLS, plan, reply)
