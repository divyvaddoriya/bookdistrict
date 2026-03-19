from fastapi import APIRouter, Depends

from app.api.deps import authorize, get_catalog_service
from app.core.enums import Role
from app.db.entities import User
from app.schemas.catalog import ShowCreateRequest, ShowResponse
from app.services.catalog_service import CatalogService

router = APIRouter(prefix="/shows", tags=["shows"])

@router.get("/public", response_model=list[dict])
def public_shows(catalog_service: CatalogService = Depends(get_catalog_service)) -> list[dict]:
    """No auth required — for public movie detail pages."""
    return catalog_service.get_all_shows()

@router.post("", response_model=ShowResponse)
def create_show(
    payload: ShowCreateRequest,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> ShowResponse:
    return catalog_service.create_show(user=user, payload=payload)

@router.get("", response_model=list[dict])
def list_shows(
    user: User = Depends(authorize(Role.USER, Role.MULTIPLEX_OWNER, Role.ADMIN)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> list[dict]:
    if user.role == Role.MULTIPLEX_OWNER:
        return catalog_service.get_owner_shows(owner_id=user.id)
    return catalog_service.get_all_shows()
