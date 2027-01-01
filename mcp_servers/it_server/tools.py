from mcp_servers.shared.auth import action_scope, authorize
from .client import create_demo_ticket, search_knowledge, ticket_status
from .config import PERMISSION
from .schemas import TicketStatus


def register_tools(mcp):
    @mcp.tool()
    def search_it_knowledge(actor: str, query: str = "VPN") -> dict:
        """Search the tenant-safe IT knowledge base."""
        authorize(actor, PERMISSION)
        return {"results": search_knowledge(query)[:3]}

    @mcp.tool()
    def create_ticket(actor: str, action_id: str, description: str) -> dict:
        """Create a P2 ITSM ticket for the signed caller."""
        scope = action_scope("create_ticket", action_id, {"action_id": action_id, "description": description})
        user = authorize(actor, PERMISSION, scope)
        return create_demo_ticket(user, action_id, description)

    @mcp.tool()
    def get_ticket_status(actor: str, ticket_id: str) -> TicketStatus:
        """Read an ITSM ticket only when the caller created it."""
        return ticket_status(authorize(actor, PERMISSION), ticket_id)
