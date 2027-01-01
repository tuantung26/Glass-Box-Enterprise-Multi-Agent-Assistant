from langchain_core.messages import AIMessage


def final_response(state):
    answer = "\n\n".join(state["agent_results"])
    return {
        "final_answer": answer,
        "messages": [AIMessage(content=answer)],
        "trace_events": [{
            "kind": "final",
            "node": "final",
            "sections": len(state["agent_results"]),
            "characters": len(answer),
            "file": "src/assistant/graph/nodes/final_response.py",
        }],
    }
