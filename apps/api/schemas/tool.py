from pydantic import BaseModel


class ApprovalPreview(BaseModel):
    id: str
    description: str
    arguments: dict[str, str]
    expires_at: float | None = None
