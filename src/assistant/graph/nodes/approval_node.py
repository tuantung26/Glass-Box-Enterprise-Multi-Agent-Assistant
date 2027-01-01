from time import perf_counter

from langgraph.types import interrupt

from src.assistant.mcp_client.executor import execute
from src.assistant.repositories.audit import record_tool
from src.assistant.security.approval import is_valid_approval
from src.assistant.security.rbac import USERS
from src.assistant.tools.registry import TOOLS as REGISTERED_TOOLS

from .specialist import summarize_result


def approval_node(agents):
    async def run(state):
        pending = state["pending"]
        approved = interrupt(pending)
        user = USERS[state["user_id"]]
        request = pending["call"]
        tool_name = request["name"]
        meta = REGISTERED_TOOLS.get(tool_name)
        server = meta.server if meta else "unknown"
        agent = agents[pending["agent"]]
        started = perf_counter()
        trace_item = {
            "kind": "approval_decision",
            "node": "approval",
            "agent": pending["agent"],
            "tool": tool_name,
            "server": server,
            "approval_id": pending["id"],
            "approved": bool(approved is True),
            "arguments": dict(request.get("arguments", {})),
            "file": "src/assistant/graph/nodes/approval_node.py",
        }
        if approved is True:
            if not is_valid_approval(pending, pending["agent"], request):
                record_tool(user, tool_name, "expired")
                answer = "Yêu cầu phê duyệt đã hết hạn hoặc không còn hợp lệ."
                trace_item["status"] = "expired"
                trace_item["duration_ms"] = round((perf_counter() - started) * 1000, 1)
            else:
                try:
                    result = await execute(agent, user, request, approval_id=pending["id"])
                    answer = agent.reply([result])
                    trace_item["status"] = "ok"
                    trace_item["duration_ms"] = round((perf_counter() - started) * 1000, 1)
                    trace_item["preview"] = summarize_result(tool_name, result)
                except (PermissionError, RuntimeError) as error:
                    answer = str(error)
                    trace_item["status"] = "denied" if isinstance(error, PermissionError) else "error"
                    trace_item["duration_ms"] = round((perf_counter() - started) * 1000, 1)
                    trace_item["preview"] = {"error": str(error)}
        else:
            record_tool(user, tool_name, "rejected")
            answer = "Bạn đã từ chối thao tác."
            trace_item["status"] = "rejected"
            trace_item["duration_ms"] = round((perf_counter() - started) * 1000, 1)

        return {
            "pending": None,
            "agent_results": [*state["agent_results"], answer],
            "trace_events": [trace_item],
        }

    return run
