from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.host import router as host_router
from app.api.movies import router as movies_router
from app.api.multiplex import router as multiplex_router
from app.api.shows import router as shows_router
from app.api.stats import router as stats_router
from app.api.bookings import router as bookings_router
from app.api.websocket import router as websocket_router
from app.api.seats import router as seats_router
from app.core.config import load_settings
from app.db.database import Database
from app.repositories.repository import Repository
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.catalog_service import CatalogService
from app.services.email_service import EmailService
from app.services.redis_service import RedisService
from app.services.stats_service import StatsService
from app.services.seat_service import SeatService
from app.services.seat_availability_service import SeatAvailabilityService
from app.services.seat_lock_service import SeatLockService
from app.services.seat_booking_service import SeatBookingService
from app.services.websocket_manager import ConnectionManager
from app.services.lock_expiry_job import LockExpiryJob
from app.middleware.error_handler import error_handler_middleware, register_exception_handlers


def create_app() -> FastAPI:
    settings = load_settings()
    database = Database(settings.database_url)
    redis_service = RedisService(settings.redis_url)
    repository = Repository(database)
    email_service = EmailService(settings)
    auth_service = AuthService(repository, settings, email_service)
    admin_service = AdminService(repository)
    catalog_service = CatalogService(repository)
    booking_service = BookingService(repository, redis_service, settings)
    stats_service = StatsService(repository)
    
    # Initialize WebSocket manager first (needed by other services)
    websocket_manager = ConnectionManager()
    
    # Initialize seat booking services with WebSocket manager
    seat_service = SeatService(repository)
    seat_availability_service = SeatAvailabilityService(repository)
    seat_lock_service = SeatLockService(
        repository, 
        settings,
        redis_service=redis_service,
        websocket_manager=websocket_manager
    )
    seat_booking_service = SeatBookingService(repository, settings)
    
    # Initialize background jobs
    lock_expiry_job = LockExpiryJob(repository, websocket_manager)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Startup
        database.init_schema()
        auth_service.ensure_admin_user()
        app.state.settings = settings
        app.state.database = database
        app.state.redis_service = redis_service
        app.state.repository = repository
        app.state.email_service = email_service
        app.state.auth_service = auth_service
        app.state.admin_service = admin_service
        app.state.catalog_service = catalog_service
        app.state.booking_service = booking_service
        app.state.stats_service = stats_service
        app.state.seat_service = seat_service
        app.state.seat_availability_service = seat_availability_service
        app.state.seat_lock_service = seat_lock_service
        app.state.seat_booking_service = seat_booking_service
        app.state.websocket_manager = websocket_manager
        app.state.lock_expiry_job = lock_expiry_job
        
        # Start background jobs
        websocket_manager.start_heartbeat()
        lock_expiry_job.start()
        
        yield
        
        # Shutdown
        websocket_manager.stop_heartbeat()
        lock_expiry_job.stop()

    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    
    # Register exception handlers
    register_exception_handlers(app)
    
    # Add error handler middleware
    app.middleware("http")(error_handler_middleware)
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(admin_router)
    app.include_router(host_router)
    app.include_router(multiplex_router)
    app.include_router(movies_router)
    app.include_router(shows_router)
    app.include_router(bookings_router)
    app.include_router(stats_router)
    app.include_router(websocket_router)
    app.include_router(seats_router, prefix="/api")
    return app


app = create_app()
