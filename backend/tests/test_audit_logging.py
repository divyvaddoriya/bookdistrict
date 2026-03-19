"""
Tests for audit logging repository methods.

Requirements: 26.1-26.5
"""
import pytest
from datetime import datetime, timedelta, timezone
from app.repositories.repository import Repository
from app.db.entities import AuditLog


def test_create_audit_log(repository: Repository, test_seat_show):
    """Test creating an audit log entry."""
    # Create an audit log entry
    audit_log = repository.create_audit_log(
        seat_show_id=test_seat_show["id"],
        user_id=test_seat_show["user_id"],
        action="LOCK",
        previous_status="AVAILABLE",
        new_status="LOCKED",
        metadata={"seat_identifier": "A1", "lock_duration_seconds": 300}
    )
    
    # Verify the audit log was created
    assert audit_log.id is not None
    assert audit_log.seat_show_id == test_seat_show["id"]
    assert audit_log.user_id == test_seat_show["user_id"]
    assert audit_log.action == "LOCK"
    assert audit_log.previous_status == "AVAILABLE"
    assert audit_log.new_status == "LOCKED"
    assert audit_log.metadata == {"seat_identifier": "A1", "lock_duration_seconds": 300}
    assert isinstance(audit_log.created_at, datetime)


def test_create_audit_log_without_user(repository: Repository, test_seat_show):
    """Test creating an audit log entry for system actions (no user)."""
    # Create an audit log entry for system action (lock expiry)
    audit_log = repository.create_audit_log(
        seat_show_id=test_seat_show["id"],
        user_id=None,
        action="EXPIRE",
        previous_status="LOCKED",
        new_status="AVAILABLE",
        metadata={"reason": "lock_expired"}
    )
    
    # Verify the audit log was created
    assert audit_log.id is not None
    assert audit_log.seat_show_id == test_seat_show["id"]
    assert audit_log.user_id is None
    assert audit_log.action == "EXPIRE"
    assert audit_log.previous_status == "LOCKED"
    assert audit_log.new_status == "AVAILABLE"


def test_create_audit_log_without_metadata(repository: Repository, test_seat_show):
    """Test creating an audit log entry without metadata."""
    audit_log = repository.create_audit_log(
        seat_show_id=test_seat_show["id"],
        user_id=test_seat_show["user_id"],
        action="BOOK",
        previous_status="LOCKED",
        new_status="BOOKED",
        metadata=None
    )
    
    assert audit_log.id is not None
    assert audit_log.metadata is None


def test_query_audit_logs_no_filters(repository: Repository, test_audit_logs):
    """Test querying audit logs without filters."""
    # Query all audit logs
    logs, total = repository.query_audit_logs()
    
    # Should return all logs (paginated)
    assert len(logs) > 0
    assert total >= len(logs)
    assert all(isinstance(log, AuditLog) for log in logs)
    
    # Verify logs are ordered by created_at DESC
    if len(logs) > 1:
        for i in range(len(logs) - 1):
            assert logs[i].created_at >= logs[i + 1].created_at


def test_query_audit_logs_by_user(repository: Repository, test_audit_logs):
    """Test querying audit logs filtered by user_id."""
    user_id = test_audit_logs[0]["user_id"]
    
    logs, total = repository.query_audit_logs(user_id=user_id)
    
    # All returned logs should be for the specified user
    assert all(log.user_id == user_id for log in logs)
    assert total == len([log for log in test_audit_logs if log["user_id"] == user_id])


def test_query_audit_logs_by_show(repository: Repository, test_audit_logs):
    """Test querying audit logs filtered by show_id."""
    show_id = test_audit_logs[0]["show_id"]
    
    logs, total = repository.query_audit_logs(show_id=show_id)
    
    # All returned logs should be for the specified show
    assert len(logs) > 0
    assert total > 0


def test_query_audit_logs_by_action(repository: Repository, test_audit_logs):
    """Test querying audit logs filtered by action."""
    logs, total = repository.query_audit_logs(action="LOCK")
    
    # All returned logs should have the specified action
    assert all(log.action == "LOCK" for log in logs)


def test_query_audit_logs_by_date_range(repository: Repository, test_audit_logs):
    """Test querying audit logs filtered by date range."""
    now = datetime.now(timezone.utc)
    from_date = now - timedelta(hours=1)
    to_date = now + timedelta(hours=1)
    
    logs, total = repository.query_audit_logs(
        from_date=from_date,
        to_date=to_date
    )
    
    # All returned logs should be within the date range
    assert all(from_date <= log.created_at <= to_date for log in logs)


def test_query_audit_logs_pagination(repository: Repository, test_audit_logs):
    """Test audit log pagination."""
    # Get first page
    logs_page1, total = repository.query_audit_logs(page=1, per_page=2)
    
    # Get second page
    logs_page2, total2 = repository.query_audit_logs(page=2, per_page=2)
    
    # Verify pagination
    assert len(logs_page1) <= 2
    assert len(logs_page2) <= 2
    assert total == total2  # Total should be the same
    
    # Pages should have different logs
    if len(logs_page1) > 0 and len(logs_page2) > 0:
        assert logs_page1[0].id != logs_page2[0].id


def test_query_audit_logs_combined_filters(repository: Repository, test_audit_logs):
    """Test querying audit logs with multiple filters combined."""
    user_id = test_audit_logs[0]["user_id"]
    show_id = test_audit_logs[0]["show_id"]
    
    logs, total = repository.query_audit_logs(
        user_id=user_id,
        show_id=show_id,
        action="LOCK"
    )
    
    # All returned logs should match all filters
    for log in logs:
        assert log.user_id == user_id
        assert log.action == "LOCK"


def test_query_audit_logs_empty_result(repository: Repository):
    """Test querying audit logs with filters that match nothing."""
    # Use a non-existent user ID
    logs, total = repository.query_audit_logs(
        user_id="00000000-0000-0000-0000-000000000000"
    )
    
    assert len(logs) == 0
    assert total == 0
