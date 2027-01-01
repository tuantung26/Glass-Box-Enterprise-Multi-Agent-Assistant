from src.assistant.security.rbac import ROLE_PERMISSIONS, USERS


def validate_context(state):
    user = USERS.get(state["user_id"])
    if user is None or user.tenant != state["tenant_id"]:
        raise PermissionError("Ngữ cảnh người dùng không hợp lệ.")
    return {
        "trace_events": [{
            "kind": "context",
            "node": "context",
            "user": user.id,
            "name": user.name,
            "tenant": user.tenant,
            "department": user.department,
            "role": user.role,
            "permissions": list(ROLE_PERMISSIONS[user.role]),
            "file": "src/assistant/graph/nodes/context_node.py",
        }],
    }
