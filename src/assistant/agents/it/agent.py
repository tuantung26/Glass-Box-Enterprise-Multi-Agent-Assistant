import re

from src.assistant.agents.base import Agent, call
from src.assistant.rag.embeddings import normalize

from .tools import TOOLS


def plan(message):
    text = normalize(message.partition(":")[0])
    if "tao ticket" in text:
        return [call("create_ticket", description=message)]
    ticket = re.search(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", text)
    if "ticket" in text and ticket:
        return [call("get_ticket_status", ticket_id=ticket.group())]
    return [call("search_it_knowledge", query=message)]


def reply(results):
    result = results[0]
    if "results" in result:
        articles = result["results"]
        if not articles:
            return "Không tìm thấy bài hướng dẫn phù hợp. Hãy tạo ticket IT để được hỗ trợ."
        article = articles[0]
        steps = " → ".join(article["steps"])
        return f"{article['title']}: {steps}"
    if result.get("status") == "simulated":
        return f"Đã tạo ticket demo · {result['id']} · ưu tiên {result.get('priority', 'P2')} · SLA {result.get('sla', '8 business hours')}"
    if "status" in result and "priority" in result:
        if result["status"] == "unknown":
            return "Không tìm thấy ticket."
        lifecycle = {"open": "mở", "closed": "đóng"}.get(result["status"], result["status"])
        return f"Ticket {result['id']} đang {lifecycle} · ưu tiên {result['priority']} · SLA {result['sla']}"
    status = {"open": "Ticket đang mở", "unknown": "Không tìm thấy ticket"}
    return f"{status[result['status']]} · {result['id']}"


agent = Agent(TOOLS, plan, reply)
