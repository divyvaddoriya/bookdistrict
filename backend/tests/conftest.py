import pytest
import sys
from pathlib import Path
from datetime import datetime, timezone
import uuid

# Add parent directory to path so we can import app
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.database import Database
from app.repositories.repository import Repository
from app.core.config import load_settings
from app.core.enums import Role, ApprovalStatus


@pytest.fixture
def db():
    """Create a database connection for testing."""
    settings = load_settings()
    return Database(settings.database_url)


@pytest.fixture
def repository(db: Database) -> Repository:
    """Create a repository instance."""
    return Repository(db)


@pytest.fixture
def test_user(repository: Repository):
    """Create a test user."""
    unique_id = str(uuid.uuid4())[:8]
    user = repository.create_user(
        identifier=f"test_audit_user_{unique_id}@example.com",
        full_name="Test Audit User",
        role=Role.USER,
        approval_status=ApprovalStatus.APPROVED,
        password_hash=None,
        now=datetime.now(timezone.utc),
    )
    return user


@pytest.fixture
def test_multiplex_owner(repository: Repository):
    """Create a test multiplex owner."""
    unique_id = str(uuid.uuid4())[:8]
    owner = repository.create_user(
        identifier=f"owner_audit_{unique_id}@example.com",
        full_name="Test Owner",
        role=Role.MULTIPLEX_OWNER,
        approval_status=ApprovalStatus.APPROVED,
        password_hash=None,
        now=datetime.now(timezone.utc),
    )
    return owner


@pytest.fixture
def test_show(repository: Repository, test_multiplex_owner):
    """Create a test show with seats for audit logging tests."""
    now = datetime.now(timezone.utc)
    
    # Create multiplex
    multiplex = repository.create_multiplex(
        name="Test Multiplex Audit",
        city="Test City",
        owner_user_id=test_multiplex_owner.id,
        now=now,
    )
    
    # Create screen
    screen = repository.create_screen(
        multiplex_id=multiplex.id,
        name="Screen 1",
        capacity=50,
        now=now,
    )
    
    # Create seats manually
    seats_data = []
    for row in ["A", "B"]:
        for col in range(1, 6):  # 5 columns
            seats_data.append({
                "row_label": row,
                "column_number": col,
                "seat_type": "REGULAR"
            })
    
    seats = repository.create_seats(
        screen_id=screen.id,
        seats=seats_data
    )
    
    # Set pricing
    repository.upsert_seat_pricing(
        screen_id=screen.id,
        seat_type="REGULAR",
        price_cents=20000,
    )
    
    # Create movie
    movie = repository.create_movie(
        title="Test Movie Audit",
        description="Test Description",
        duration_minutes=120,
        language="English",
        now=now,
    )
    
    # Create show
    show = repository.create_show(
        movie_id=movie.id,
        screen_id=screen.id,
        start_time=now,
        end_time=now,
        base_price_cents=20000,
        now=now,
    )
    
    # Initialize seat_shows
    repository.initialize_seat_shows(
        show_id=show.id,
        screen_id=screen.id,
    )
    
    return {
        "id": show.id,
        "screen_id": screen.id,
        "seats": seats,
    }


@pytest.fixture
def test_seat_show(repository: Repository, test_show, test_user):
    """Create a test seat_show for audit logging."""
    # Get the first seat_show
    seat_shows = repository.get_show_seat_shows(show_id=test_show["id"])
    
    return {
        "id": seat_shows[0].id,
        "show_id": test_show["id"],
        "user_id": test_user.id,
    }


@pytest.fixture
def test_audit_logs(repository: Repository, test_seat_show, test_user):
    """Create multiple audit log entries for testing queries."""
    logs = []
    
    # Create LOCK action
    log1 = repository.create_audit_log(
        seat_show_id=test_seat_show["id"],
        user_id=test_user.id,
        action="LOCK",
        previous_status="AVAILABLE",
        new_status="LOCKED",
        metadata={"seat_identifier": "A1"}
    )
    logs.append({
        "id": log1.id,
        "user_id": test_user.id,
        "show_id": test_seat_show["show_id"],
        "action": "LOCK"
    })
    
    # Create BOOK action
    log2 = repository.create_audit_log(
        seat_show_id=test_seat_show["id"],
        user_id=test_user.id,
        action="BOOK",
        previous_status="LOCKED",
        new_status="BOOKED",
        metadata={"seat_identifier": "A1"}
    )
    logs.append({
        "id": log2.id,
        "user_id": test_user.id,
        "show_id": test_seat_show["show_id"],
        "action": "BOOK"
    })
    
    # Create EXPIRE action (system action, no user)
    log3 = repository.create_audit_log(
        seat_show_id=test_seat_show["id"],
        user_id=None,
        action="EXPIRE",
        previous_status="LOCKED",
        new_status="AVAILABLE",
        metadata={"reason": "lock_expired"}
    )
    logs.append({
        "id": log3.id,
        "user_id": None,
        "show_id": test_seat_show["show_id"],
        "action": "EXPIRE"
    })
    
    return logs
