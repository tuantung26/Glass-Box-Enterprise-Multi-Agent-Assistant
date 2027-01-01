"""Glass-Box Studio services: zero-side-effect Role Perspective simulation and live topology."""
import os

from src.assistant.agents import AGENTS
from src.assistant.agents.supervisor.agent import route_agents_with_strategy
from src.assistant.config.settings import ENVIRONMENT, redis_url
from src.assistant.llm.factory import routing_model
from src.assistant.security.rbac import ROLE_PERMISSIONS, USERS, User
from src.assistant.tools.filters import select_tool
from src.assistant.tools.local_tools import LOCAL_TOOLS
from src.assistant.tools.registry import TOOLS as REGISTERED_TOOLS


async def simulate_perspectives(message: str, viewer: User) -> dict:
    """Dry-run routing, tool allowlists, RBAC, and approval policies across personas.

    Zero MCP execution and zero cross-tenant data access: only evaluates deterministic
    policy rules so users can inspect how identity & permissions shape the graph.
    """
    routed_agents, strategy = await route_agents_with_strategy(message)
    perspectives = []

    for persona in USERS.values():
        steps = []
        for agent_name in routed_agents:
            agent = AGENTS[agent_name]
            planned = agent.plan(message)
            if not planned:
                steps.append({
                    "agent": agent_name,
                    "tool": None,
                    "server": "local",
                    "permission": None,
                    "outcome": "direct",
                    "reason": "Trả lời trực tiếp không cần gọi tool.",
                })
                continue

            for call in planned:
                tool_name = call["name"]
                if tool_name in LOCAL_TOOLS and tool_name in agent.tools:
                    steps.append({
                        "agent": agent_name,
                        "tool": tool_name,
                        "server": "local",
                        "permission": "local",
                        "outcome": "local",
                        "reason": "Tool chạy nội bộ trong backend, không qua MCP.",
                    })
                    continue

                meta = REGISTERED_TOOLS.get(tool_name)
                try:
                    tool = select_tool(agent, persona, tool_name)
                except PermissionError as error:
                    steps.append({
                        "agent": agent_name,
                        "tool": tool_name,
                        "server": meta.server if meta else "unknown",
                        "permission": meta.permission if meta else "unknown",
                        "outcome": "denied",
                        "reason": str(error),
                    })
                    continue

                if tool.approval:
                    steps.append({
                        "agent": agent_name,
                        "tool": tool_name,
                        "server": tool.server,
                        "permission": tool.permission,
                        "outcome": "approval_required",
                        "reason": f"Dừng tại LangGraph interrupt() — {tool.approval}.",
                    })
                else:
                    steps.append({
                        "agent": agent_name,
                        "tool": tool_name,
                        "server": tool.server,
                        "permission": tool.permission,
                        "outcome": "allowed",
                        "reason": f"Đạt allowlist & quyền '{tool.permission}' → gọi {tool.server} MCP.",
                    })

        perspectives.append({
            "user": {
                "id": persona.id,
                "name": persona.name,
                "tenant": persona.tenant,
                "department": persona.department,
                "role": persona.role,
                "permissions": list(ROLE_PERMISSIONS[persona.role]),
                "is_current": persona.id == viewer.id,
            },
            "steps": steps,
            "rag_scope": (
                f"tenant={persona.tenant.upper()} · "
                f"(owner={persona.id} | visibility=tenant | dept={persona.department})"
            ),
        })

    return {
        "message": message,
        "strategy": strategy,
        "routed_agents": routed_agents,
        "current_user_id": viewer.id,
        "perspectives": perspectives,
    }


def studio_overview(user: User) -> dict:
    has_redis = bool(redis_url())
    has_postgres = bool(os.environ.get("ASSISTANT_POSTGRES_URL"))
    return {
        "environment": ENVIRONMENT,
        "backends": {
            "auth_store": "redis" if has_redis else "memory",
            "rate_limiter": "redis" if has_redis else "memory",
            "checkpointer": "postgres" if has_postgres else "memory",
            "vector_store": "qdrant-local",
            "llm_routing": "openai-compatible" if routing_model() is not None else "local-rules",
        },
        "counts": {
            "agents": len(AGENTS),
            "tools": len(REGISTERED_TOOLS),
            "mcp_servers": len({tool.server for tool in REGISTERED_TOOLS.values()}),
            "personas": len(USERS),
        },
        "user": {
            "id": user.id,
            "name": user.name,
            "tenant": user.tenant,
            "department": user.department,
            "role": user.role,
            "permissions": list(ROLE_PERMISSIONS[user.role]),
        },
    }
