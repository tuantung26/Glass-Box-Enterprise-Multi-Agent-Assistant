from time import perf_counter

from src.assistant.mcp_client.executor import execute
from src.assistant.repositories.audit import record_tool
from src.assistant.security.approval import request_approval
from src.assistant.security.rbac import USERS
from src.assistant.tools.filters import select_tool
from src.assistant.tools.local_tools import LOCAL_TOOLS
from src.assistant.tools.registry import TOOLS as REGISTERED_TOOLS


def summarize_result(tool_name, result):
    if tool_name == "search_documents" and isinstance(result, dict):
        matches = result.get("matches", [])
        return {
            "hits": len(matches),
            "citations": [
                {
                    "title": chunk.get("title", ""),
                    "position": chunk.get("position", 0),
                    "snippet": str(chunk.get("text", ""))[:180],
                }
                for chunk in matches
            ],
        }
    if isinstance(result, dict):
        preview = {}
        for key, value in result.items():
            if isinstance(value, str) and len(value) > 180:
                preview[key] = value[:180] + "…"
            else:
                preview[key] = value
        return preview
    return {"value": str(result)[:180]}


def specialist(name, agent):
    async def run(state):
        user = USERS[state["user_id"]]
        results = []
        trace = []
        try:
            for request in agent.plan(state["task"]):
                tool_name = request["name"]
                args = dict(request.get("arguments", {}))
                if tool_name in LOCAL_TOOLS and tool_name in agent.tools:
                    started = perf_counter()
                    output = LOCAL_TOOLS[tool_name]()
                    elapsed = round((perf_counter() - started) * 1000, 1)
                    results.append(output)
                    trace.append({
                        "kind": "tool",
                        "node": name,
                        "agent": name,
                        "tool": tool_name,
                        "server": "local",
                        "permission": "local",
                        "status": "ok",
                        "duration_ms": elapsed,
                        "arguments": args,
                        "preview": summarize_result(tool_name, output),
                        "file": f"src/assistant/agents/{name}/agent.py",
                    })
                    continue

                meta = REGISTERED_TOOLS.get(tool_name)
                try:
                    tool = select_tool(agent, user, tool_name)
                except PermissionError as error:
                    record_tool(user, tool_name, "denied")
                    trace.append({
                        "kind": "gate",
                        "node": name,
                        "agent": name,
                        "tool": tool_name,
                        "server": meta.server if meta else "unknown",
                        "permission": meta.permission if meta else "unknown",
                        "allowed": False,
                        "requires_approval": bool(meta and meta.approval),
                        "reason": str(error),
                        "file": "src/assistant/tools/filters.py",
                    })
                    raise

                trace.append({
                    "kind": "gate",
                    "node": name,
                    "agent": name,
                    "tool": tool_name,
                    "server": tool.server,
                    "permission": tool.permission,
                    "allowed": True,
                    "requires_approval": bool(tool.approval),
                    "reason": "Cần human approval trước khi thực thi." if tool.approval else "Đạt allowlist & RBAC.",
                    "file": "src/assistant/tools/filters.py",
                })

                if tool.approval:
                    pending = request_approval(name, request, tool.approval)
                    trace.append({
                        "kind": "approval_gate",
                        "node": name,
                        "agent": name,
                        "tool": tool_name,
                        "server": tool.server,
                        "approval_id": pending["id"],
                        "description": tool.approval,
                        "arguments": args,
                        "expires_at": pending["expires_at"],
                        "file": "src/assistant/graph/nodes/approval_node.py",
                    })
                    return {"pending": pending, "trace_events": trace}

                started = perf_counter()
                try:
                    output = await execute(agent, user, request)
                except (PermissionError, RuntimeError) as error:
                    elapsed = round((perf_counter() - started) * 1000, 1)
                    trace.append({
                        "kind": "tool",
                        "node": name,
                        "agent": name,
                        "tool": tool_name,
                        "server": tool.server,
                        "permission": tool.permission,
                        "status": "denied" if isinstance(error, PermissionError) else "error",
                        "duration_ms": elapsed,
                        "arguments": args,
                        "preview": {"error": str(error)},
                        "file": "src/assistant/mcp_client/executor.py",
                    })
                    raise
                elapsed = round((perf_counter() - started) * 1000, 1)
                results.append(output)
                trace.append({
                    "kind": "tool",
                    "node": name,
                    "agent": name,
                    "tool": tool_name,
                    "server": tool.server,
                    "permission": tool.permission,
                    "status": "ok",
                    "duration_ms": elapsed,
                    "arguments": args,
                    "preview": summarize_result(tool_name, output),
                    "file": "src/assistant/mcp_client/executor.py",
                })
            answer = agent.reply(results)
        except (PermissionError, RuntimeError) as error:
            answer = str(error)
        return {"agent_results": [*state["agent_results"], answer], "trace_events": trace}

    return run
