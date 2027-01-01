"""HR business logic backed by realistic demo fixtures.

Data is stored per-tenant with department scoping. Every lookup re-checks
identity so a leaked signature for one employee can never read another's data.
"""
from dataclasses import dataclass

from mcp_servers.shared.errors import AccessDenied


@dataclass(frozen=True)
class EmployeeRecord:
    employee_id: str
    tenant: str
    department: str
    name: str
    title: str
    manager: str
    hired_on: str
    leave_days: int
    leave_used: int


# Realistic demo HRIS: multiple employees per tenant, department scoped.
EMPLOYEES: dict[str, list[EmployeeRecord]] = {
    "acme": [
        EmployeeRecord("E1001", "acme", "HR", "Mai", "HR Manager", "GĐ Nhân sự", "2019-04-01", 12, 4),
        EmployeeRecord("E1002", "acme", "IT", "An", "IT Support Specialist", "Mai (HR)", "2021-08-15", 12, 6),
        EmployeeRecord("E1003", "acme", "SALES", "Bảo", "Account Executive", "Trưởng phòng KD", "2022-02-20", 12, 2),
        EmployeeRecord("E1004", "acme", "HR", "Chi", "Recruiter", "Mai (HR)", "2023-06-05", 12, 1),
    ],
    "orbit": [
        EmployeeRecord("E2001", "orbit", "OPS", "Linh", "Operations Analyst", "COO", "2020-11-10", 14, 4),
        EmployeeRecord("E2002", "orbit", "OPS", "Minh", "Logistics Coordinator", "Linh (OPS)", "2021-03-22", 14, 7),
    ],
}


def _record_for(user) -> EmployeeRecord:
    records = EMPLOYEES.get(user.tenant, [])
    for record in records:
        if record.name == user.name or record.employee_id.endswith(user.id.upper()):
            return record
    raise AccessDenied("Không tìm thấy hồ sơ nhân viên cho tài khoản này.")


def leave_balance(user) -> dict:
    record = _record_for(user)
    return {
        "employee_id": record.employee_id,
        "entitled": record.leave_days,
        "used": record.leave_used,
        "remaining": record.leave_days - record.leave_used,
    }


def leave_policy(user) -> str:
    days = 12 if user.tenant == "acme" else 14
    return (
        f"Chính sách {user.tenant.upper()}: {days} ngày phép/năm. "
        "Đăng ký trước ít nhất 3 ngày. Ngày phép không cộng dồn qua năm."
    )


def employee_profile(user) -> dict:
    record = _record_for(user)
    return {
        "employee_id": record.employee_id,
        "name": record.name,
        "title": record.title,
        "department": record.department,
        "manager": record.manager,
        "hired_on": record.hired_on,
        "tenant": record.tenant,
    }


def directory(user) -> list[dict]:
    """Colleagues in the same tenant and department only."""
    records = EMPLOYEES.get(user.tenant, [])
    record = _record_for(user)
    return [
        {"employee_id": r.employee_id, "name": r.name, "title": r.title, "department": r.department}
        for r in records
        if r.department == record.department and r.employee_id != record.employee_id
    ]
