from src.assistant.agents.supervisor.agent import route_agents_with_strategy
from src.assistant.config.settings import MAX_AGENT_STEPS


async def supervisor(state):
    if state["iteration_count"] == 0:
        queue, strategy = await route_agents_with_strategy(state["task"])
    else:
        queue, strategy = state["queue"], "queue"
    if not queue or state["iteration_count"] >= MAX_AGENT_STEPS:
        return {
            "current_agent": "final",
            "trace_events": [{
                "kind": "routing",
                "node": "supervisor",
                "iteration": state["iteration_count"],
                "selected_agent": "final",
                "remaining_queue": [],
                "strategy": strategy,
                "file": "src/assistant/graph/nodes/supervisor.py",
            }],
        }
    return {
        "current_agent": queue[0],
        "queue": queue[1:],
        "iteration_count": state["iteration_count"] + 1,
        "trace_events": [{
            "kind": "routing",
            "node": "supervisor",
            "iteration": state["iteration_count"] + 1,
            "selected_agent": queue[0],
            "remaining_queue": queue[1:],
            "strategy": strategy,
            "file": "src/assistant/graph/nodes/supervisor.py",
        }],
    }
