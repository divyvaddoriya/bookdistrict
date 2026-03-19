from __future__ import annotations

from contextlib import contextmanager

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover
    psycopg = None
    dict_row = None


SCHEMA_SQL = """
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL,
    approval_status TEXT NOT NULL,
    password_hash TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS otp_challenges (
    identifier TEXT NOT NULL,
    purpose TEXT NOT NULL,
    code TEXT NOT NULL,
    full_name TEXT,
    role TEXT,
    password_hash TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    expires_at TEXT NOT NULL,
    resend_available_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (identifier, purpose)
);

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    host_user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    event_date TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (host_user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS multiplexes (
    id TEXT PRIMARY KEY,
    owner_user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (owner_user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS movies (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL,
    language TEXT NOT NULL,
    description TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS screens (
    id TEXT PRIMARY KEY,
    multiplex_id TEXT NOT NULL,
    name TEXT NOT NULL,
    capacity INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (multiplex_id) REFERENCES multiplexes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS shows (
    id TEXT PRIMARY KEY,
    movie_id TEXT NOT NULL,
    screen_id TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    base_price_cents INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
    FOREIGN KEY (screen_id) REFERENCES screens(id) ON DELETE CASCADE
);

-- ============================================================================
-- SEATS TABLE: Static seat configuration for screens
-- ============================================================================
CREATE TABLE IF NOT EXISTS seats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    screen_id TEXT NOT NULL REFERENCES screens(id) ON DELETE CASCADE,
    row_label VARCHAR(10) NOT NULL,
    column_number INTEGER NOT NULL,
    seat_type VARCHAR(20) NOT NULL CHECK (seat_type IN ('REGULAR', 'PREMIUM', 'VIP')),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Ensure no duplicate seats in a screen
    CONSTRAINT unique_seat_position UNIQUE (screen_id, row_label, column_number)
);

-- ============================================================================
-- SEAT_SHOWS TABLE: Per-show seat availability
-- ============================================================================
CREATE TABLE IF NOT EXISTS seat_shows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    show_id TEXT NOT NULL REFERENCES shows(id) ON DELETE CASCADE,
    seat_id UUID NOT NULL REFERENCES seats(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'LOCKED', 'BOOKED')),
    locked_by TEXT REFERENCES users(id) ON DELETE SET NULL,
    lock_expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Ensure each seat appears only once per show
    CONSTRAINT unique_seat_per_show UNIQUE (show_id, seat_id)
);

-- ============================================================================
-- BOOKINGS TABLE: Updated for seat booking system
-- ============================================================================
CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    show_id TEXT NOT NULL REFERENCES shows(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'CONFIRMED', 'CANCELLED')),
    total_amount_cents INTEGER NOT NULL CHECK (total_amount_cents >= 0),
    payment_reference VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Add missing columns to existing bookings table if they don't exist
DO $$
BEGIN
    -- Add payment_reference column if it doesn't exist
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'bookings' AND column_name = 'payment_reference') THEN
        ALTER TABLE bookings ADD COLUMN payment_reference VARCHAR(255);
    END IF;
    
    -- Add updated_at column if it doesn't exist
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'bookings' AND column_name = 'updated_at') THEN
        ALTER TABLE bookings ADD COLUMN updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW();
    END IF;
    
    -- Update created_at column type if it's text
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'bookings' AND column_name = 'created_at' AND data_type = 'text') THEN
        ALTER TABLE bookings ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE USING created_at::timestamp with time zone;
    END IF;
END $$;

-- ============================================================================
-- BOOKING_SEATS TABLE: Junction table linking bookings to seats
-- ============================================================================
CREATE TABLE IF NOT EXISTS booking_seats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    seat_show_id UUID NOT NULL REFERENCES seat_shows(id) ON DELETE CASCADE,
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Ensure each seat_show is booked only once
    CONSTRAINT unique_seat_show_booking UNIQUE (seat_show_id)
);

-- ============================================================================
-- SEAT_PRICING TABLE: Pricing configuration per screen and seat type
-- ============================================================================
CREATE TABLE IF NOT EXISTS seat_pricing (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    screen_id TEXT NOT NULL REFERENCES screens(id) ON DELETE CASCADE,
    seat_type VARCHAR(20) NOT NULL CHECK (seat_type IN ('REGULAR', 'PREMIUM', 'VIP')),
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- One price per seat type per screen
    CONSTRAINT unique_screen_seat_type_pricing UNIQUE (screen_id, seat_type)
);

-- ============================================================================
-- SEAT_AUDIT_LOG TABLE: Audit trail for seat operations
-- ============================================================================
CREATE TABLE IF NOT EXISTS seat_audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seat_show_id UUID NOT NULL REFERENCES seat_shows(id) ON DELETE CASCADE,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(50) NOT NULL,
    previous_status VARCHAR(20),
    new_status VARCHAR(20),
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Keep legacy tickets table for backward compatibility
CREATE TABLE IF NOT EXISTS tickets (
    id TEXT PRIMARY KEY,
    booking_id TEXT NOT NULL,
    show_id TEXT NOT NULL,
    seat_identifier TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (show_id) REFERENCES shows(id) ON DELETE CASCADE
);
"""


INDEXES_AND_FUNCTIONS_SQL = """
-- ============================================================================
-- TABLE COMMENTS
-- ============================================================================
COMMENT ON TABLE seats IS 'Physical seat configuration for each screen';
COMMENT ON COLUMN seats.row_label IS 'Row identifier (A, B, C, etc.)';
COMMENT ON COLUMN seats.column_number IS 'Column number within the row (1, 2, 3, etc.)';
COMMENT ON COLUMN seats.seat_type IS 'Seat classification affecting pricing';

COMMENT ON TABLE seat_shows IS 'Dynamic per-show seat availability and locking state';
COMMENT ON COLUMN seat_shows.status IS 'Current availability: AVAILABLE, LOCKED, or BOOKED';
COMMENT ON COLUMN seat_shows.locked_by IS 'User ID who locked the seat (NULL if not locked)';
COMMENT ON COLUMN seat_shows.lock_expires_at IS 'Timestamp when lock expires (NULL if not locked)';

COMMENT ON TABLE bookings IS 'Confirmed seat reservations';
COMMENT ON COLUMN bookings.total_amount_cents IS 'Total booking amount in cents';
COMMENT ON COLUMN bookings.payment_reference IS 'External payment gateway reference';

COMMENT ON TABLE booking_seats IS 'Junction table linking bookings to specific seats with pricing';
COMMENT ON COLUMN booking_seats.price_cents IS 'Price paid for this specific seat in cents';

COMMENT ON TABLE seat_pricing IS 'Pricing configuration for different seat types per screen';

COMMENT ON TABLE seat_audit_log IS 'Audit trail for all seat state changes';
COMMENT ON COLUMN seat_audit_log.action IS 'Action performed: LOCK, UNLOCK, BOOK, CANCEL, EXPIRE';
COMMENT ON COLUMN seat_audit_log.metadata IS 'Additional context as JSON';

-- ============================================================================
-- INDEXES FOR PERFORMANCE OPTIMIZATION
-- ============================================================================

-- Index for querying all seats in a screen
CREATE INDEX IF NOT EXISTS idx_seats_screen_id ON seats(screen_id);

-- Index for seat type queries (pricing lookups)
CREATE INDEX IF NOT EXISTS idx_seats_screen_type ON seats(screen_id, seat_type);

-- Critical index for seat availability queries
CREATE INDEX IF NOT EXISTS idx_seat_shows_show_status ON seat_shows(show_id, status);

-- Index for finding specific seat in a show
CREATE INDEX IF NOT EXISTS idx_seat_shows_show_seat ON seat_shows(show_id, seat_id);

-- Index for lock expiry job
CREATE INDEX IF NOT EXISTS idx_seat_shows_lock_expiry ON seat_shows(lock_expires_at) 
    WHERE status = 'LOCKED';

-- Index for user's locked seats
CREATE INDEX IF NOT EXISTS idx_seat_shows_locked_by ON seat_shows(locked_by) 
    WHERE status = 'LOCKED';

-- Index for user's booking history
CREATE INDEX IF NOT EXISTS idx_bookings_user_id ON bookings(user_id);

-- Index for show's bookings
CREATE INDEX IF NOT EXISTS idx_bookings_show_id ON bookings(show_id);

-- Index for booking status queries
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(status);

-- Composite index for user's bookings by status
CREATE INDEX IF NOT EXISTS idx_bookings_user_status ON bookings(user_id, status);

-- Index for finding all seats in a booking
CREATE INDEX IF NOT EXISTS idx_booking_seats_booking_id ON booking_seats(booking_id);

-- Index for finding booking by seat_show
CREATE INDEX IF NOT EXISTS idx_booking_seats_seat_show_id ON booking_seats(seat_show_id);

-- Index for pricing lookups
CREATE INDEX IF NOT EXISTS idx_seat_pricing_screen_id ON seat_pricing(screen_id);

-- Index for querying audit logs by seat_show
CREATE INDEX IF NOT EXISTS idx_audit_log_seat_show ON seat_audit_log(seat_show_id);

-- Index for querying audit logs by user
CREATE INDEX IF NOT EXISTS idx_audit_log_user ON seat_audit_log(user_id);

-- Index for querying audit logs by time
CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON seat_audit_log(created_at DESC);

-- Index for querying audit logs by action
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON seat_audit_log(action);

-- ============================================================================
-- TRIGGERS: Automatic timestamp updates
-- ============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_seat_shows_updated_at ON seat_shows;
CREATE TRIGGER update_seat_shows_updated_at
    BEFORE UPDATE ON seat_shows
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_bookings_updated_at ON bookings;
CREATE TRIGGER update_bookings_updated_at
    BEFORE UPDATE ON bookings
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_seat_pricing_updated_at ON seat_pricing;
CREATE TRIGGER update_seat_pricing_updated_at
    BEFORE UPDATE ON seat_pricing
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function to initialize seat_shows for a new show
CREATE OR REPLACE FUNCTION initialize_seat_shows_for_show(p_show_id TEXT, p_screen_id TEXT)
RETURNS INTEGER AS $$
DECLARE
    v_count INTEGER;
BEGIN
    INSERT INTO seat_shows (show_id, seat_id, status)
    SELECT p_show_id, id, 'AVAILABLE'
    FROM seats
    WHERE screen_id = p_screen_id;
    
    GET DIAGNOSTICS v_count = ROW_COUNT;
    RETURN v_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION initialize_seat_shows_for_show IS 'Creates seat_show records for all seats in a screen when a show is created';

-- Function to release expired locks
CREATE OR REPLACE FUNCTION release_expired_locks()
RETURNS INTEGER AS $$
DECLARE
    v_count INTEGER;
BEGIN
    UPDATE seat_shows
    SET status = 'AVAILABLE',
        locked_by = NULL,
        lock_expires_at = NULL,
        updated_at = NOW()
    WHERE status = 'LOCKED'
      AND lock_expires_at < NOW();
    
    GET DIAGNOSTICS v_count = ROW_COUNT;
    RETURN v_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION release_expired_locks IS 'Releases all expired seat locks, called by cron job';
"""


class Database:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def init_schema(self) -> None:
        self._ensure_driver()
        with self.connect() as connection:
            with connection.cursor() as cursor:
                # Create tables first
                cursor.execute(SCHEMA_SQL)
                # Then create indexes, triggers, and functions
                cursor.execute(INDEXES_AND_FUNCTIONS_SQL)

    @contextmanager
    def connect(self):
        self._ensure_driver()
        connection = psycopg.connect(self.database_url, row_factory=dict_row)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _ensure_driver() -> None:
        if psycopg is None:
            raise RuntimeError(
                "PostgreSQL driver not installed. Install 'psycopg[binary]' before running the backend."
            )
