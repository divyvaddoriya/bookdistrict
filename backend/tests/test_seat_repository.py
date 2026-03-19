"""
Unit tests for seat configuration repository methods (Task 3.1).
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock

from app.repositories.repository import Repository
from app.core.enums import SeatType
from app.db.entities import Seat, SeatPricing


class TestSeatRepository:
    """Test suite for seat configuration repository methods."""

    def setup_method(self):
        """Set up test fixtures."""
        self.mock_db = Mock()
        self.mock_connection = Mock()
        self.mock_cursor = Mock()
        
        # Setup mock chain for context managers
        self.mock_db.connect.return_value = self.mock_connection
        self.mock_connection.__enter__.return_value = self.mock_connection
        self.mock_connection.__exit__.return_value = None
        self.mock_connection.cursor.return_value = self.mock_cursor
        self.mock_cursor.__enter__.return_value = self.mock_cursor
        self.mock_cursor.__exit__.return_value = None
        
        self.repository = Repository(self.mock_db)

    def test_create_seats_success(self):
        """Test successful seat creation."""
        # Arrange
        screen_id = "test-screen-123"
        seats_data = [
            {"row_label": "A", "column_number": 1, "seat_type": "REGULAR"},
            {"row_label": "A", "column_number": 2, "seat_type": "PREMIUM"},
        ]
        
        # Act
        result = self.repository.create_seats(screen_id=screen_id, seats=seats_data)
        
        # Assert
        assert len(result) == 2
        assert all(isinstance(seat, Seat) for seat in result)
        assert result[0].row_label == "A"
        assert result[0].column_number == 1
        assert result[0].seat_type == SeatType.REGULAR
        assert result[1].seat_type == SeatType.PREMIUM
        
        # Verify database calls
        self.mock_cursor.execute.assert_any_call("BEGIN")
        self.mock_cursor.execute.assert_any_call("COMMIT")
        assert self.mock_cursor.execute.call_count >= 4  # BEGIN + 2 INSERTs + COMMIT

    def test_create_seats_rollback_on_error(self):
        """Test that transaction is rolled back on error."""
        # Arrange
        screen_id = "test-screen-123"
        seats_data = [{"row_label": "A", "column_number": 1, "seat_type": "REGULAR"}]
        
        # Make the INSERT fail
        self.mock_cursor.execute.side_effect = [None, Exception("Database error")]
        
        # Act & Assert
        with pytest.raises(Exception, match="Database error"):
            self.repository.create_seats(screen_id=screen_id, seats=seats_data)
        
        # Verify rollback was called
        self.mock_cursor.execute.assert_any_call("ROLLBACK")

    def test_get_screen_seats_success(self):
        """Test successful retrieval of screen seats."""
        # Arrange
        screen_id = "test-screen-123"
        mock_rows = [
            {
                "id": "seat-1",
                "screen_id": screen_id,
                "row_label": "A",
                "column_number": 1,
                "seat_type": "REGULAR",
                "created_at": datetime.now()
            },
            {
                "id": "seat-2", 
                "screen_id": screen_id,
                "row_label": "A",
                "column_number": 2,
                "seat_type": "PREMIUM",
                "created_at": datetime.now()
            }
        ]
        self.mock_cursor.fetchall.return_value = mock_rows
        
        # Act
        result = self.repository.get_screen_seats(screen_id=screen_id)
        
        # Assert
        assert len(result) == 2
        assert all(isinstance(seat, Seat) for seat in result)
        assert result[0].row_label == "A"
        assert result[0].column_number == 1
        assert result[1].column_number == 2
        
        # Verify correct SQL query with ordering
        expected_sql = """
                    SELECT * FROM seats 
                    WHERE screen_id = %s 
                    ORDER BY row_label ASC, column_number ASC
                    """
        self.mock_cursor.execute.assert_called_once()
        call_args = self.mock_cursor.execute.call_args
        assert "ORDER BY row_label ASC, column_number ASC" in call_args[0][0]

    def test_update_seat_type_success(self):
        """Test successful seat type update."""
        # Arrange
        seat_id = "seat-123"
        new_seat_type = "PREMIUM"
        
        # Mock successful update (1 row affected)
        self.mock_cursor.rowcount = 1
        
        # Mock the SELECT query after update
        mock_row = {
            "id": seat_id,
            "screen_id": "screen-123",
            "row_label": "A",
            "column_number": 1,
            "seat_type": new_seat_type,
            "created_at": datetime.now()
        }
        self.mock_cursor.fetchone.return_value = mock_row
        
        # Act
        result = self.repository.update_seat_type(seat_id=seat_id, seat_type=new_seat_type)
        
        # Assert
        assert isinstance(result, Seat)
        assert result.seat_type == SeatType.PREMIUM
        assert result.id == seat_id
        
        # Verify UPDATE query was called
        self.mock_cursor.execute.assert_any_call(
            "UPDATE seats SET seat_type = %s WHERE id = %s",
            (new_seat_type, seat_id)
        )

    def test_update_seat_type_not_found(self):
        """Test seat type update when seat not found."""
        # Arrange
        seat_id = "nonexistent-seat"
        new_seat_type = "PREMIUM"
        
        # Mock no rows affected
        self.mock_cursor.rowcount = 0
        
        # Act & Assert
        with pytest.raises(ValueError, match="Seat with id nonexistent-seat not found"):
            self.repository.update_seat_type(seat_id=seat_id, seat_type=new_seat_type)

    def test_delete_seat_success(self):
        """Test successful seat deletion."""
        # Arrange
        seat_id = "seat-123"
        
        # Mock check_seat_has_future_bookings to return False
        self.repository.check_seat_has_future_bookings = Mock(return_value=False)
        
        # Mock successful deletion (1 row affected)
        self.mock_cursor.rowcount = 1
        
        # Act
        self.repository.delete_seat(seat_id=seat_id)
        
        # Assert
        self.repository.check_seat_has_future_bookings.assert_called_once_with(seat_id=seat_id)
        self.mock_cursor.execute.assert_called_with("DELETE FROM seats WHERE id = %s", (seat_id,))

    def test_delete_seat_with_future_bookings(self):
        """Test seat deletion when seat has future bookings."""
        # Arrange
        seat_id = "seat-123"
        
        # Mock check_seat_has_future_bookings to return True
        self.repository.check_seat_has_future_bookings = Mock(return_value=True)
        
        # Act & Assert
        with pytest.raises(ValueError, match="Seat has future bookings and cannot be deleted"):
            self.repository.delete_seat(seat_id=seat_id)
        
        # Verify DELETE was not called
        delete_calls = [call for call in self.mock_cursor.execute.call_args_list 
                       if call[0][0].startswith("DELETE")]
        assert len(delete_calls) == 0

    def test_delete_seat_not_found(self):
        """Test seat deletion when seat not found."""
        # Arrange
        seat_id = "nonexistent-seat"
        
        # Mock check_seat_has_future_bookings to return False
        self.repository.check_seat_has_future_bookings = Mock(return_value=False)
        
        # Mock no rows affected
        self.mock_cursor.rowcount = 0
        
        # Act & Assert
        with pytest.raises(ValueError, match="Seat with id nonexistent-seat not found"):
            self.repository.delete_seat(seat_id=seat_id)

    def test_check_seat_has_future_bookings_true(self):
        """Test checking seat with future bookings."""
        # Arrange
        seat_id = "seat-123"
        self.mock_cursor.fetchone.return_value = {"count": 2}
        
        # Act
        result = self.repository.check_seat_has_future_bookings(seat_id=seat_id)
        
        # Assert
        assert result is True
        
        # Verify correct SQL query
        expected_sql_parts = [
            "SELECT COUNT(*) as count",
            "FROM seat_shows ss",
            "JOIN shows s ON ss.show_id = s.id",
            "WHERE ss.seat_id = %s",
            "AND s.start_time::timestamp with time zone > NOW()",
            "AND ss.status IN ('LOCKED', 'BOOKED')"
        ]
        
        call_args = self.mock_cursor.execute.call_args[0][0]
        for part in expected_sql_parts:
            assert part in call_args

    def test_check_seat_has_future_bookings_false(self):
        """Test checking seat without future bookings."""
        # Arrange
        seat_id = "seat-123"
        self.mock_cursor.fetchone.return_value = {"count": 0}
        
        # Act
        result = self.repository.check_seat_has_future_bookings(seat_id=seat_id)
        
        # Assert
        assert result is False

    def test_upsert_seat_pricing_success(self):
        """Test successful seat pricing upsert."""
        # Arrange
        screen_id = "screen-123"
        seat_type = "PREMIUM"
        price_cents = 3000
        
        mock_row = {
            "id": "pricing-123",
            "screen_id": screen_id,
            "seat_type": seat_type,
            "price_cents": price_cents,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        self.mock_cursor.fetchone.return_value = mock_row
        
        # Act
        result = self.repository.upsert_seat_pricing(
            screen_id=screen_id,
            seat_type=seat_type,
            price_cents=price_cents
        )
        
        # Assert
        assert isinstance(result, SeatPricing)
        assert result.screen_id == screen_id
        assert result.seat_type == SeatType.PREMIUM
        assert result.price_cents == price_cents
        
        # Verify UPSERT query
        call_args = self.mock_cursor.execute.call_args[0][0]
        assert "INSERT INTO seat_pricing" in call_args
        assert "ON CONFLICT (screen_id, seat_type)" in call_args
        assert "DO UPDATE SET" in call_args

    def test_get_screen_pricing_success(self):
        """Test successful retrieval of screen pricing."""
        # Arrange
        screen_id = "screen-123"
        mock_rows = [
            {
                "id": "pricing-1",
                "screen_id": screen_id,
                "seat_type": "REGULAR",
                "price_cents": 2000,
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "id": "pricing-2",
                "screen_id": screen_id,
                "seat_type": "PREMIUM",
                "price_cents": 3000,
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            }
        ]
        self.mock_cursor.fetchall.return_value = mock_rows
        
        # Act
        result = self.repository.get_screen_pricing(screen_id=screen_id)
        
        # Assert
        assert len(result) == 2
        assert all(isinstance(pricing, SeatPricing) for pricing in result)
        assert result[0].seat_type == SeatType.REGULAR
        assert result[0].price_cents == 2000
        assert result[1].seat_type == SeatType.PREMIUM
        assert result[1].price_cents == 3000
        
        # Verify correct SQL query
        self.mock_cursor.execute.assert_called_with(
            "SELECT * FROM seat_pricing WHERE screen_id = %s ORDER BY seat_type",
            (screen_id,)
        )