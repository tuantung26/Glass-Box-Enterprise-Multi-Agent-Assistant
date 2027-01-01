from mcp_servers.shared.auth import authorize
from .config import PERMISSION
from .schemas import DirectoryEntry, EmployeeProfile, LeaveBalance
from .services import directory, employee_profile, leave_balance, leave_policy


def register_tools(mcp):
    @mcp.tool()
    def get_leave_balance(actor: str) -> LeaveBalance:
        """Read the signed caller's detailed leave balance."""
        return leave_balance(authorize(actor, PERMISSION))

    @mcp.tool()
    def get_leave_policy(actor: str) -> dict:
        """Read the signed caller's tenant leave policy."""
        return {"policy": leave_policy(authorize(actor, PERMISSION))}

    @mcp.tool()
    def get_employee_profile(actor: str) -> EmployeeProfile:
        """Read the signed caller's employee profile."""
        return employee_profile(authorize(actor, PERMISSION))

    @mcp.tool()
    def search_colleagues(actor: str) -> dict:
        """Find colleagues in the caller's department and tenant."""
        return {"colleagues": directory(authorize(actor, PERMISSION))}
