from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.core.enums import ApprovalStatus, BookingStatus, OtpPurpose, Role, SeatStatus, SeatType


@dataclass(slots=True)
class User:
    id: str
    identifier: str
    full_name: str
    role: Role
    approval_status: ApprovalStatus
    password_hash: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class OtpChallenge:
    identifier: str
    purpose: OtpPurpose
    code: str
    full_name: str | None
    role: Role | None
    password_hash: str | None
    attempts: int
    expires_at: datetime
    resend_available_at: datetime
    created_at: datetime


@dataclass(slots=True)
class EventRecord:
    id: str
    host_user_id: str
    title: str
    description: str | None
    event_date: datetime
    created_at: datetime


@dataclass(slots=True)
class MultiplexRecord:
    id: str
    owner_user_id: str
    name: str
    city: str
    created_at: datetime


@dataclass(slots=True)
class MovieRecord:
    id: str
    title: str
    duration_minutes: int
    language: str
    description: str | None
    created_at: datetime


@dataclass(slots=True)
class ScreenRecord:
    id: str
    multiplex_id: str
    name: str
    capacity: int
    created_at: datetime


@dataclass(slots=True)
class ShowRecord:
    id: str
    movie_id: str
    screen_id: str
    start_time: datetime
    end_time: datetime
    base_price_cents: int
    created_at: datetime


@dataclass(slots=True)
class BookingRecord:
    id: str
    user_id: str
    show_id: str
    status: str
    total_amount_cents: int
    created_at: datetime


@dataclass(slots=True)
class TicketRecord:
    id: str
    booking_id: str
    show_id: str
    seat_identifier: str
    status: str
    created_at: datetime


# Seat Booking System Entities

@dataclass(slots=True)
class Seat:
    id: str
    screen_id: str
    row_label: str
    column_number: int
    seat_type: SeatType
    created_at: datetime

    @property
    def seat_identifier(self) -> str:
        """Human-readable seat reference in format {row_label}{column_number}."""
        return f"{self.row_label}{self.column_number}"


@dataclass(slots=True)
class SeatShow:
    id: str
    show_id: str
    seat_id: str
    status: SeatStatus
    locked_by: str | None
    lock_expires_at: datetime | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class SeatShowWithDetails:
    """SeatShow joined with Seat and pricing information."""
    id: str
    show_id: str
    seat_id: str
    status: SeatStatus
    locked_by: str | None
    lock_expires_at: datetime | None
    row_label: str
    column_number: int
    seat_type: SeatType
    price_cents: int
    created_at: datetime
    updated_at: datetime
    
    @property
    def seat_identifier(self) -> str:
        """Human-readable seat reference in format {row_label}{column_number}."""
        return f"{self.row_label}{self.column_number}"


@dataclass(slots=True)
class Booking:
    id: str
    user_id: str
    show_id: str
    status: BookingStatus
    total_amount_cents: int
    payment_reference: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class BookingSeat:
    id: str
    booking_id: str
    seat_show_id: str
    price_cents: int
    created_at: datetime


@dataclass(slots=True)
class BookedSeatDetail:
    """Detailed information about a booked seat."""
    seat_show_id: str
    seat_identifier: str
    seat_type: SeatType
    price_cents: int
    row_label: str
    column_number: int


@dataclass(slots=True)
class BookingWithDetails:
    """Booking with seat details and show information."""
    id: str
    user_id: str
    show_id: str
    status: BookingStatus
    total_amount_cents: int
    payment_reference: str | None
    created_at: datetime
    updated_at: datetime
    # Seat details
    seats: list[BookedSeatDetail]
    # Show details
    movie_title: str
    screen_name: str
    start_time: datetime


@dataclass(slots=True)
class SeatPricing:
    id: str
    screen_id: str
    seat_type: SeatType
    price_cents: int
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class AuditLog:
    id: str
    seat_show_id: str
    user_id: str | None
    action: str
    previous_status: str | None
    new_status: str | None
    metadata: dict | None
    created_at: datetime
