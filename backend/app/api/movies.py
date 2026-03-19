from fastapi import APIRouter, Depends

from app.api.deps import authorize, get_catalog_service
from app.core.enums import Role
from app.db.entities import User
from app.schemas.catalog import MovieCreateRequest, MovieResponse
from app.services.catalog_service import CatalogService

router = APIRouter(prefix="/movies", tags=["movies"])

@router.post("", response_model=MovieResponse)
def create_movie(
    payload: MovieCreateRequest,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER, Role.ADMIN)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> MovieResponse:
    return catalog_service.create_movie(user=user, payload=payload)

@router.get("", response_model=list[MovieResponse])
def list_movies(
    user: User = Depends(authorize(Role.USER, Role.MULTIPLEX_OWNER, Role.ADMIN)),
    catalog_service: CatalogService = Depends(get_catalog_service),
) -> list[MovieResponse]:
    return catalog_service.list_movies()
