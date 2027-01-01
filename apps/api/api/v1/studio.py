from fastapi import APIRouter

from apps.api.dependencies import CurrentUser
from apps.api.schemas.chat import SimulationRequest
from src.assistant.services.studio import simulate_perspectives, studio_overview

router = APIRouter(prefix="/studio", tags=["studio"])


@router.get("/overview")
def overview(user: CurrentUser):
    return studio_overview(user)


@router.post("/simulate")
async def simulate(body: SimulationRequest, user: CurrentUser):
    return await simulate_perspectives(body.message, user)
