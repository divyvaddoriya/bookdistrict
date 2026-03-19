import pytest
from unittest.mock import Mock, patch, MagicMock
from app.services.redis_service import RedisService


@pytest.fixture
def mock_redis_client():
    return Mock()


@pytest.fixture
def redis_service(mock_redis_client):
    service = RedisService()
    service.client = mock_redis_client
    return service


def test_lock_seat_success(redis_service, mock_redis_client):
    """Test successful seat locking."""
    mock_redis_client.set.return_value = True
    
    result = redis_service.lock_seat(show_id="show-1", seat_id="A1", user_id="user-1")
    
    assert result is True
    mock_redis_client.set.assert_called_once_with(
        "lock:show-1:A1", "user-1", nx=True, ex=300
    )


def test_lock_seat_already_locked(redis_service, mock_redis_client):
    """Test seat locking fails when already locked."""
    mock_redis_client.set.return_value = None
    
    result = redis_service.lock_seat(show_id="show-1", seat_id="A1", user_id="user-1")
    
    assert result is False


def test_unlock_seat_success(redis_service, mock_redis_client):
    """Test successful seat unlocking."""
    mock_redis_client.get.return_value = "user-1"
    mock_redis_client.delete.return_value = 1
    
    result = redis_service.unlock_seat(show_id="show-1", seat_id="A1", user_id="user-1")
    
    assert result is True
    mock_redis_client.get.assert_called_once_with("lock:show-1:A1")
    mock_redis_client.delete.assert_called_once_with("lock:show-1:A1")


def test_unlock_seat_not_owner(redis_service, mock_redis_client):
    """Test unlocking fails when user doesn't own the lock."""
    mock_redis_client.get.return_value = "other-user"
    
    result = redis_service.unlock_seat(show_id="show-1", seat_id="A1", user_id="user-1")
    
    assert result is False
    mock_redis_client.delete.assert_not_called()


def test_get_seat_lock_owner(redis_service, mock_redis_client):
    """Test retrieving seat lock owner."""
    mock_redis_client.get.return_value = "user-1"
    
    owner = redis_service.get_seat_lock_owner(show_id="show-1", seat_id="A1")
    
    assert owner == "user-1"
    mock_redis_client.get.assert_called_once_with("lock:show-1:A1")


def test_get_all_locked_seats(redis_service, mock_redis_client):
    """Test retrieving all locked seats for a show."""
    mock_redis_client.keys.return_value = [
        "lock:show-1:A1",
        "lock:show-1:A2",
        "lock:show-1:B1",
    ]
    mock_redis_client.get.side_effect = ["user-1", "user-2", "user-1"]
    
    locked = redis_service.get_all_locked_seats(show_id="show-1")
    
    assert locked == {"A1": "user-1", "A2": "user-2", "B1": "user-1"}
    mock_redis_client.keys.assert_called_once_with("lock:show-1:*")


def test_unlock_all_user_seats(redis_service, mock_redis_client):
    """Test unlocking all seats locked by a user."""
    mock_redis_client.keys.return_value = [
        "lock:show-1:A1",
        "lock:show-1:A2",
        "lock:show-1:B1",
    ]
    mock_redis_client.get.side_effect = ["user-1", "user-2", "user-1"]
    mock_redis_client.delete.return_value = 1
    
    count = redis_service.unlock_all_user_seats(show_id="show-1", user_id="user-1")
    
    assert count == 2
    assert mock_redis_client.delete.call_count == 2


def test_extend_seat_lock_success(redis_service, mock_redis_client):
    """Test extending seat lock."""
    mock_redis_client.get.return_value = "user-1"
    mock_redis_client.expire.return_value = True
    
    result = redis_service.extend_seat_lock(show_id="show-1", seat_id="A1", user_id="user-1")
    
    assert result is True
    mock_redis_client.expire.assert_called_once_with("lock:show-1:A1", 300)


def test_extend_seat_lock_not_owner(redis_service, mock_redis_client):
    """Test extending lock fails when user doesn't own it."""
    mock_redis_client.get.return_value = "other-user"
    
    result = redis_service.extend_seat_lock(show_id="show-1", seat_id="A1", user_id="user-1")
    
    assert result is False
    mock_redis_client.expire.assert_not_called()
