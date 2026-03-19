from fastapi import APIRouter, Depends

from app.api.deps import authorize, get_catalog_service
from app.core.enums import Role
from app.db.entities import User
from app.schemas.catalog import EventCreateRequest, EventResponse
from app.services.catalog_service import CatalogService


router = APIRouter(prefix="/host", tags=["host"])


@router.post("/event", response_model=EventResponse)
def create_event(
    payload: EventCreateRequest,
    user: User = Depends(authorize(Role.HOST)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> EventResponse:
    return catalog_service.create_event(user=user, payload=payload)
