# Task 3.4 Completion: Booking Repository Methods

## Overview

Successfully implemented all booking repository methods as specified in task 3.4 of the complete-seat-booking-system spec.

## Implemented Methods

### 1. `create_booking()`
**Purpose:** Create a booking record with PENDING status

**Signature:**
```python
def create_booking(
    self,
    *,
    user_id: str,
    show_id: str,
    total_amount_cents: int,
    status: str = "PENDING"
) -> Booking
```

**Features:**
- Generates unique booking ID
- Sets created_at and updated_at timestamps
- Returns Booking entity with all fields
- Supports custom status (defaults to PENDING)

**Requirements Satisfied:** 5.3, 18.1-18.5

---

### 2. `create_booking_seats()`
**Purpose:** Create booking_seats junction records linking booking to seats

**Signature:**
```python
def create_booking_seats(
    self,
    *,
    booking_id: str,
    seat_show_ids: list[str],
    prices: dict[str, int]
) -> list[BookingSeat]
```

**Features:**
- Creates multiple booking_seat records in one call
- Maps seat_show_id to price_cents using provided dictionary
- Returns list of created BookingSeat entities
- Generates unique IDs for each booking_seat

**Requirements Satisfied:** 5.4

---

### 3. `update_booking_status()`
**Purpose:** Update booking status and optionally set payment reference

**Signature:**
```python
def update_booking_status(
    self,
    *,
    booking_id: str,
    status: str,
    payment_reference: str | None = None
) -> Booking
```

**Features:**
- Updates booking status (PENDING → CONFIRMED, etc.)
- Optionally sets payment_reference for confirmed bookings
- Updates updated_at timestamp automatically
- Returns updated Booking entity

**Requirements Satisfied:** 5.3, 18.2

---

### 4. `get_booking()`
**Purpose:** Retrieve booking by ID

**Signature:**
```python
def get_booking(self, *, booking_id: str) -> Booking | None
```

**Features:**
- Returns Booking entity if found
- Returns None if booking doesn't exist
- Includes all booking fields (status, payment_reference, etc.)

**Requirements Satisfied:** 18.1-18.5

---

### 5. `get_booking_with_details()`
**Purpose:** Retrieve booking with complete seat and show information

**Signature:**
```python
def get_booking_with_details(
    self,
    *,
    booking_id: str
) -> BookingWithDetails | None
```

**Features:**
- Joins bookings, booking_seats, seat_shows, seats, shows, movies, screens
- Returns BookingWithDetails entity with:
  - All booking fields
  - List of BookedSeatDetail (seat_identifier, seat_type, price_cents, row/column)
  - Show details (movie_title, screen_name, start_time)
- Seats ordered by row_label and column_number
- Returns None if booking doesn't exist

**Requirements Satisfied:** 18.1-18.5

---

### 6. `get_user_bookings()`
**Purpose:** Retrieve user's bookings with pagination and filtering

**Signature:**
```python
def get_user_bookings(
    self,
    *,
    user_id: str,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0
) -> list[BookingWithDetails]
```

**Features:**
- Returns list of BookingWithDetails for user
- Optional status filter (PENDING, CONFIRMED, CANCELLED)
- Pagination support with limit and offset
- Ordered by created_at DESC (newest first)
- Includes all seat and show details for each booking
- Efficient query with single database round-trip for seats

**Requirements Satisfied:** 18.1-18.5

---

## New Entities Added

### `BookedSeatDetail`
```python
@dataclass(slots=True)
class BookedSeatDetail:
    """Detailed information about a booked seat."""
    seat_identifier: str
    seat_type: SeatType
    price_cents: int
    row_label: str
    column_number: int
```

### `BookingWithDetails`
```python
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
```

---

## Helper Methods Added

### `_booking_from_row()`
Converts database row to Booking entity with proper type conversions

### `_booking_seat_from_row()`
Converts database row to BookingSeat entity

### `_booking_with_details_from_row()`
Converts database row and seats list to BookingWithDetails entity

---

## Database Schema Support

All methods work with the existing database schema:

### `bookings` table
- id (UUID, PK)
- user_id (UUID, FK to users)
- show_id (UUID, FK to shows)
- status (VARCHAR: PENDING, CONFIRMED, CANCELLED)
- total_amount_cents (INTEGER)
- payment_reference (VARCHAR, nullable)
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)

### `booking_seats` table
- id (UUID, PK)
- booking_id (UUID, FK to bookings)
- seat_show_id (UUID, FK to seat_shows)
- price_cents (INTEGER)
- created_at (TIMESTAMP)

---

## Testing

### Integration Test Results
All tests passed successfully:

✓ create_booking() - Creates booking records  
✓ create_booking_seats() - Creates booking_seats junction records  
✓ update_booking_status() - Updates status and payment reference  
✓ get_booking() - Retrieves booking by ID  
✓ get_booking_with_details() - Retrieves booking with seats and show info  
✓ get_user_bookings() - Retrieves user bookings with pagination and filtering  

### Test Coverage
- Basic booking creation
- Booking seats creation with pricing
- Status updates with payment references
- Booking retrieval by ID
- Booking with full details (seats + show info)
- User bookings list with pagination
- Status filtering
- Pagination correctness

---

## Requirements Mapping

### Requirement 5.1-5.8: Booking Confirmation
- ✓ 5.3: Create Booking record with status PENDING
- ✓ 5.4: Create BookingSeat records for each seat with price_cents
- ✓ 5.5-5.8: Support for transaction-based booking (used by service layer)

### Requirement 18.1-18.5: Booking Record Structure
- ✓ 18.1: Store booking records with user_id, show_id, total_amount_cents, status
- ✓ 18.2: Support booking status values: PENDING, CONFIRMED, CANCELLED
- ✓ 18.3: Create BookingSeat junction records linking booking_id to seat_show_id
- ✓ 18.4: Store price_cents for each individual seat
- ✓ 18.5: Record creation timestamp for all bookings

---

## Files Modified

1. **backend/app/db/entities.py**
   - Added `BookedSeatDetail` dataclass
   - Added `BookingWithDetails` dataclass

2. **backend/app/repositories/repository.py**
   - Added `create_booking()` method
   - Added `create_booking_seats()` method
   - Updated `update_booking_status()` method (enhanced with payment_reference)
   - Added `get_booking()` method
   - Added `get_booking_with_details()` method
   - Added `get_user_bookings()` method
   - Added `_booking_from_row()` helper
   - Added `_booking_seat_from_row()` helper
   - Added `_booking_with_details_from_row()` helper
   - Updated imports to include new entities

---

## Integration with Existing System

These repository methods integrate seamlessly with:

1. **Task 3.3 (Atomic Seat Locking)**
   - `book_seats_atomic()` updates seat_shows to BOOKED
   - Booking methods create the booking records after seats are locked

2. **Task 2.1 (Entities)**
   - Uses existing Booking and BookingSeat entities
   - Extends with BookingWithDetails for rich queries

3. **Task 2.2 (Schemas)**
   - Repository methods return entities that map to API schemas
   - BookingWithDetails aligns with BookingDetailResponse schema

4. **Database Schema (Task 1.1)**
   - All methods use existing bookings and booking_seats tables
   - Proper foreign key relationships maintained

---

## Next Steps

Task 3.4 is complete. The next task in the implementation plan is:

**Task 3.5:** Implement audit logging repository methods
- create_audit_log()
- query_audit_logs() with filtering and pagination

These booking repository methods are ready for use by the service layer (Task 4.4: BookingService).

---

## Verification

Run the integration test to verify all methods:

```bash
cd backend
python test_booking_methods.py
```

Expected output: All tests pass with detailed verification of each method.
