from __future__ import annotations

from dataclasses import asdict

from fastapi import HTTPException, status

from app.core.enums import ApprovalStatus, Role
from app.core.security import utc_now
from app.db.entities import User
from app.repositories.repository import Repository
from app.schemas.catalog import (
    EventCreateRequest, EventResponse, 
    MultiplexCreateRequest, MultiplexResponse,
    MovieCreateRequest, MovieResponse,
    ScreenCreateRequest, ScreenResponse,
    ShowCreateRequest, ShowResponse
)


class CatalogService:
    def __init__(self, repository: Repository) -> None:
        self.repository = repository

    def create_event(self, *, user: User, payload: EventCreateRequest) -> EventResponse:
        self._assert_approved_role(user=user, role=Role.HOST)
        event = self.repository.create_event(
            host_user_id=user.id,
            title=payload.title,
            description=payload.description,
            event_date=payload.event_date,
            now=utc_now(),
        )
        return EventResponse(**asdict(event))

    def create_multiplex(self, *, user: User, payload: MultiplexCreateRequest) -> MultiplexResponse:
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)
        multiplex = self.repository.create_multiplex(
            owner_user_id=user.id,
            name=payload.name,
            city=payload.city,
            now=utc_now(),
        )
        return MultiplexResponse(**asdict(multiplex))

    def list_multiplexes(self, *, user: User) -> list[MultiplexResponse]:
        multiplexes = self.repository.list_multiplexes(owner_id=user.id if user.role == Role.MULTIPLEX_OWNER else None)
        return [MultiplexResponse(**asdict(m)) for m in multiplexes]

    def create_movie(self, *, user: User, payload: MovieCreateRequest) -> MovieResponse:
        if user.role not in [Role.ADMIN, Role.MULTIPLEX_OWNER]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins or owners can create movies")
        
        movie = self.repository.create_movie(
            title=payload.title,
            duration_minutes=payload.duration_minutes,
            language=payload.language,
            description=payload.description,
            now=utc_now(),
        )
        return MovieResponse(**asdict(movie))

    def list_movies(self) -> list[MovieResponse]:
        movies = self.repository.list_movies()
        return [MovieResponse(**asdict(m)) for m in movies]

    def create_screen(self, *, user: User, multiplex_id: str, payload: ScreenCreateRequest) -> ScreenResponse:
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)
        
        multiplex = self.repository.get_multiplex_by_id(multiplex_id)
        if not multiplex:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Multiplex not found")
        if multiplex.owner_user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this multiplex")
            
        screen = self.repository.create_screen(
            multiplex_id=multiplex_id,
            name=payload.name,
            capacity=payload.capacity,
            now=utc_now(),
        )
        return ScreenResponse(**asdict(screen))
        
    def list_screens_by_multiplex(self, multiplex_id: str) -> list[ScreenResponse]:
        screens = self.repository.list_screens_by_multiplex(multiplex_id)
        return [ScreenResponse(**asdict(s)) for s in screens]

    def create_show(self, *, user: User, payload: ShowCreateRequest) -> ShowResponse:
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)
        
        screen = self.repository.get_screen_by_id(payload.screen_id)
        if not screen:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screen not found")
        
        # Shows must only be created after seat layout is configured for the screen.
        screen_seats = self.repository.get_screen_seats(screen_id=payload.screen_id)
        if not screen_seats:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Configure seats for this screen before creating shows",
            )
            
        multiplex = self.repository.get_multiplex_by_id(screen.multiplex_id)
        if not multiplex or multiplex.owner_user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own the multiplex for this screen")
            
        show = self.repository.create_show(
            movie_id=payload.movie_id,
            screen_id=payload.screen_id,
            start_time=payload.start_time,
            end_time=payload.end_time,
            base_price_cents=payload.base_price_cents,
            now=utc_now(),
        )

        # Create seat_show rows for booking/availability immediately after show creation.
        seat_shows_created = self.repository.initialize_seat_shows(
            show_id=show.id,
            screen_id=payload.screen_id,
        )
        if seat_shows_created == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to initialize seat availability for this show",
            )

        return ShowResponse(**asdict(show))

    def get_all_shows(self) -> list[dict]:
        return self.repository.list_all_shows()

    def get_owner_shows(self, *, owner_id: str) -> list[dict]:
        return self.repository.list_shows_by_owner(owner_id)

    @staticmethod
    def _assert_approved_role(*, user: User, role: Role) -> None:
        if user.role is not role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized")
        if user.approval_status is not ApprovalStatus.APPROVED:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account not approved")
