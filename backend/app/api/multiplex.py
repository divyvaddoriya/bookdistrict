from fastapi import APIRouter, Depends

from app.api.deps import authorize, get_catalog_service
from app.core.enums import Role
from app.db.entities import User
from app.schemas.catalog import MultiplexCreateRequest, MultiplexResponse, ScreenCreateRequest, ScreenResponse
from app.services.catalog_service import CatalogService


router = APIRouter(prefix="/multiplex", tags=["multiplex"])


@router.post("/create", response_model=MultiplexResponse)
def create_multiplex(
    payload: MultiplexCreateRequest,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> MultiplexResponse:
    return catalog_service.create_multiplex(user=user, payload=payload)

@router.post("/{multiplex_id}/screens", response_model=ScreenResponse)
def create_screen(
    multiplex_id: str,
    payload: ScreenCreateRequest,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> ScreenResponse:
    return catalog_service.create_screen(user=user, multiplex_id=multiplex_id, payload=payload)

@router.get("/{multiplex_id}/screens", response_model=list[ScreenResponse])
def list_screens(
    multiplex_id: str,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER, Role.ADMIN, Role.USER)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> list[ScreenResponse]:
    return catalog_service.list_screens_by_multiplex(multiplex_id)


@router.get("", response_model=list[MultiplexResponse])
def list_multiplexes(
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER, Role.ADMIN, Role.USER)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> list[MultiplexResponse]:
    return catalog_service.list_multiplexes(user=user)
