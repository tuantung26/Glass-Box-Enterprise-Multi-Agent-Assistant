from typing import Literal
from typing_extensions import TypedDict


class TicketStatus(TypedDict):
    id: str
    status: Literal["open", "unknown"]
    priority: str
    sla: str
    created_at: str | None