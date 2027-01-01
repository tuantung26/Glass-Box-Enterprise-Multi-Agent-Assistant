from typing_extensions import TypedDict


class LeaveBalance(TypedDict):
    employee_id: str
    entitled: int
    used: int
    remaining: int


class EmployeeProfile(TypedDict):
    employee_id: str
    name: str
    title: str
    department: str
    manager: str
    hired_on: str
    tenant: str


class DirectoryEntry(TypedDict):
    employee_id: str
    name: str
    title: str
    department: str