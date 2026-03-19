from fastapi import APIRouter, Depends

from app.api.deps import authorize, get_stats_service
from app.core.enums import Role
from app.db.entities import User
from app.schemas.stats import AdminStatsResponse, OwnerStatsResponse
from app.services.stats_service import StatsService

router = APIRouter(prefix="/stats", tags=["stats"])

@router.get("/owner", response_model=OwnerStatsResponse)
def owner_stats(
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    stats_service: StatsService = Depends(get_stats_service),
) -> OwnerStatsResponse:
    return stats_service.get_owner_stats(user=user)

@router.get("/admin", response_model=AdminStatsResponse)
def admin_stats(
    user: User = Depends(authorize(Role.ADMIN)),
    stats_service: StatsService = Depends(get_stats_service),
) -> AdminStatsResponse:
    return stats_service.get_admin_stats(user=user)
