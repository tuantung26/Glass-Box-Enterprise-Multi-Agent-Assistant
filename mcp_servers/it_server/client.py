"""Realistic ITSM demo service with tenant and requester scoping."""
import re
from datetime import datetime, timezone

from src.assistant.db.session import connect
from src.assistant.rag.embeddings import normalize
from mcp_servers.shared.actions import save_action


KNOWLEDGE_BASE = [
    {"id": "VPN-001", "title": "VPN không kết nối", "category": "network",
     "steps": ["Kiểm tra kết nối Internet", "Mở lại ứng dụng VPN", "Đăng nhập MFA", "Khởi động lại máy nếu lỗi tiếp diễn"]},
    {"id": "MFA-002", "title": "Không nhận được mã MFA", "category": "identity",
     "steps": ["Kiểm tra giờ hệ thống", "Đồng bộ ứng dụng xác thực", "Liên hệ IT để reset thiết bị"]},
    {"id": "MAIL-003", "title": "Không gửi được email", "category": "email",
     "steps": ["Kiểm tra dung lượng hộp thư", "Xác nhận địa chỉ người nhận", "Thử webmail"]},
]


def _tokens(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-z0-9]+", normalize(text)) if len(tok) > 1}


def search_knowledge(query: str) -> list[dict]:
    terms = _tokens(query)
    ranked = []
    for article in KNOWLEDGE_BASE:
        haystack = _tokens(f"{article['title']} {article['category']} {' '.join(article['steps'])}")
        score = len(terms & haystack)
        if score:
            ranked.append((score, article))
    return [{**article, "relevance": score} for score, article in sorted(ranked, key=lambda item: item[0], reverse=True)]


def create_demo_ticket(user, action_id, description):
    now = datetime.now(timezone.utc).isoformat()
    result = save_action(user, action_id, "create_ticket", {
        "description": description,
        "priority": "P2",
        "category": "general",
        "status": "open",
        "requester": user.id,
        "created_at": now,
        "sla": "8 business hours",
    })
    # The write response is distinct from the persisted lifecycle status.
    return {**result, "status": "simulated"}


def ticket_status(user, ticket_id):
    with connect() as connection:
        row = connection.execute(
            """SELECT id, payload FROM demo_actions
               WHERE id = ? AND tenant = ? AND actor = ? AND tool = 'create_ticket'""",
            (ticket_id, user.tenant, user.id),
        ).fetchone()
    if not row:
        return {"status": "unknown", "id": ticket_id}
    import json
    payload = json.loads(row[1])
    return {
        "id": ticket_id,
        "status": payload.get("status", "open"),
        "priority": payload.get("priority", "P2"),
        "sla": payload.get("sla", "8 business hours"),
        "created_at": payload.get("created_at"),
    }
