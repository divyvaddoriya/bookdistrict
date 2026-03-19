from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.core.enums import ApprovalStatus, BookingStatus, OtpPurpose, Role, SeatStatus, SeatType
from app.db.database import Database
from app.db.entities import (
    AuditLog, Booking, BookingRecord, BookingSeat, BookingWithDetails, BookedSeatDetail,
    EventRecord, MovieRecord, MultiplexRecord, OtpChallenge, ScreenRecord, Seat, 
    SeatPricing, SeatShow, SeatShowWithDetails, ShowRecord, TicketRecord, User
)


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


class Repository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_user_by_id(self, user_id: str) -> User | None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                row = cursor.fetchone()
        return self._user_from_row(row) if row else None

    def get_user_by_identifier(self, identifier: str) -> User | None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE identifier = %s", (identifier,))
                row = cursor.fetchone()
        return self._user_from_row(row) if row else None

    def create_user(
        self,
        *,
        identifier: str,
        full_name: str,
        role: Role,
        approval_status: ApprovalStatus,
        password_hash: str | None,
        now: datetime,
    ) -> User:
        user = User(
            id=str(uuid.uuid4()),
            identifier=identifier,
            full_name=full_name,
            role=role,
            approval_status=approval_status,
            password_hash=password_hash,
            created_at=now,
            updated_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (
                        id, identifier, full_name, role, approval_status, password_hash, created_at, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        user.id,
                        user.identifier,
                        user.full_name,
                        user.role.value,
                        user.approval_status.value,
                        user.password_hash,
                        user.created_at.isoformat(),
                        user.updated_at.isoformat(),
                    ),
                )
        return user

    def update_user_approval_status(
        self,
        *,
        user_id: str,
        approval_status: ApprovalStatus,
        now: datetime,
    ) -> User | None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET approval_status = %s, updated_at = %s WHERE id = %s",
                    (approval_status.value, now.isoformat(), user_id),
                )
        return self.get_user_by_id(user_id)

    def list_pending_approvals(self) -> list[User]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT * FROM users
                    WHERE approval_status = %s
                      AND role IN (%s, %s)
                    ORDER BY created_at ASC
                    """,
                    (
                        ApprovalStatus.PENDING.value,
                        Role.HOST.value,
                        Role.MULTIPLEX_OWNER.value,
                    ),
                )
                rows = cursor.fetchall()
        return [self._user_from_row(row) for row in rows]

    def upsert_otp_challenge(
        self,
        *,
        identifier: str,
        purpose: OtpPurpose,
        code: str,
        full_name: str | None,
        role: Role | None,
        password_hash: str | None,
        attempts: int,
        expires_at: datetime,
        resend_available_at: datetime,
        created_at: datetime,
    ) -> None:
        print(f"DEBUG SQL: Upserting OTP for {identifier} / {purpose.value} (code: {code})")
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO otp_challenges (
                        identifier, purpose, code, full_name, role, password_hash, attempts,
                        expires_at, resend_available_at, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT(identifier, purpose) DO UPDATE SET
                        code = EXCLUDED.code,
                        full_name = EXCLUDED.full_name,
                        role = EXCLUDED.role,
                        password_hash = EXCLUDED.password_hash,
                        attempts = EXCLUDED.attempts,
                        expires_at = EXCLUDED.expires_at,
                        resend_available_at = EXCLUDED.resend_available_at,
                        created_at = EXCLUDED.created_at
                    """,
                    (
                        identifier,
                        purpose.value,
                        code,
                        full_name,
                        role.value if role else None,
                        password_hash,
                        attempts,
                        expires_at.isoformat(),
                        resend_available_at.isoformat(),
                        created_at.isoformat(),
                    ),
                )

    def get_otp_challenge(self, *, identifier: str, purpose: OtpPurpose) -> OtpChallenge | None:
        print(f"DEBUG SQL: Fetching OTP for {identifier} / {purpose.value}")
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM otp_challenges WHERE identifier = %s AND purpose = %s",
                    (identifier, purpose.value),
                )
                row = cursor.fetchone()
        if not row:
            print(f"DEBUG SQL: No row found in DB for {identifier} / {purpose.value}")
        return self._otp_from_row(row) if row else None

    def increment_otp_attempts(self, *, identifier: str, purpose: OtpPurpose) -> None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE otp_challenges SET attempts = attempts + 1 WHERE identifier = %s AND purpose = %s",
                    (identifier, purpose.value),
                )

    def delete_otp_challenge(self, *, identifier: str, purpose: OtpPurpose) -> None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM otp_challenges WHERE identifier = %s AND purpose = %s",
                    (identifier, purpose.value),
                )

    def create_event(
        self,
        *,
        host_user_id: str,
        title: str,
        description: str | None,
        event_date: datetime,
        now: datetime,
    ) -> EventRecord:
        event = EventRecord(
            id=str(uuid.uuid4()),
            host_user_id=host_user_id,
            title=title,
            description=description,
            event_date=event_date,
            created_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO events (id, host_user_id, title, description, event_date, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        event.id,
                        event.host_user_id,
                        event.title,
                        event.description,
                        event.event_date.isoformat(),
                        event.created_at.isoformat(),
                    ),
                )
        return event

    def create_multiplex(
        self,
        *,
        owner_user_id: str,
        name: str,
        city: str,
        now: datetime,
    ) -> MultiplexRecord:
        multiplex = MultiplexRecord(
            id=str(uuid.uuid4()),
            owner_user_id=owner_user_id,
            name=name,
            city=city,
            created_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO multiplexes (id, owner_user_id, name, city, created_at) VALUES (%s, %s, %s, %s, %s)",
                    (
                        multiplex.id,
                        multiplex.owner_user_id,
                        multiplex.name,
                        multiplex.city,
                        multiplex.created_at.isoformat(),
                    ),
                )
        return multiplex

    def get_multiplex_by_id(self, multiplex_id: str) -> MultiplexRecord | None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM multiplexes WHERE id = %s", (multiplex_id,))
                row = cursor.fetchone()
        if not row:
            return None
        return MultiplexRecord(
            id=row["id"], owner_user_id=row["owner_user_id"], name=row["name"], city=row["city"], created_at=_parse_dt(row["created_at"])
        )

    def list_multiplexes(self, *, owner_id: str | None = None) -> list[MultiplexRecord]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                if owner_id:
                    cursor.execute("SELECT * FROM multiplexes WHERE owner_user_id = %s ORDER BY name ASC", (owner_id,))
                else:
                    cursor.execute("SELECT * FROM multiplexes ORDER BY name ASC")
                rows = cursor.fetchall()
        return [
            MultiplexRecord(id=r["id"], owner_user_id=r["owner_user_id"], name=r["name"], city=r["city"], created_at=_parse_dt(r["created_at"]))
            for r in rows
        ]

    def create_movie(
        self,
        *,
        title: str,
        duration_minutes: int,
        language: str,
        description: str | None,
        now: datetime,
    ) -> MovieRecord:
        movie = MovieRecord(
            id=str(uuid.uuid4()),
            title=title,
            duration_minutes=duration_minutes,
            language=language,
            description=description,
            created_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO movies (id, title, duration_minutes, language, description, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (movie.id, movie.title, movie.duration_minutes, movie.language, movie.description, movie.created_at.isoformat()),
                )
        return movie

    def list_movies(self) -> list[MovieRecord]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM movies ORDER BY created_at DESC")
                rows = cursor.fetchall()
        return [
            MovieRecord(
                id=r["id"],
                title=r["title"],
                duration_minutes=r["duration_minutes"],
                language=r["language"],
                description=r["description"],
                created_at=_parse_dt(r["created_at"]),
            ) for r in rows
        ]

    def create_screen(
        self,
        *,
        multiplex_id: str,
        name: str,
        capacity: int,
        now: datetime,
    ) -> ScreenRecord:
        screen = ScreenRecord(
            id=str(uuid.uuid4()),
            multiplex_id=multiplex_id,
            name=name,
            capacity=capacity,
            created_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO screens (id, multiplex_id, name, capacity, created_at) VALUES (%s, %s, %s, %s, %s)",
                    (screen.id, screen.multiplex_id, screen.name, screen.capacity, screen.created_at.isoformat()),
                )
        return screen

    def get_screen_by_id(self, screen_id: str) -> ScreenRecord | None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM screens WHERE id = %s", (screen_id,))
                row = cursor.fetchone()
        if not row:
            return None
        return ScreenRecord(
            id=row["id"], multiplex_id=row["multiplex_id"], name=row["name"], capacity=row["capacity"], created_at=_parse_dt(row["created_at"])
        )

    def list_screens_by_multiplex(self, multiplex_id: str) -> list[ScreenRecord]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM screens WHERE multiplex_id = %s ORDER BY name ASC", (multiplex_id,))
                rows = cursor.fetchall()
        return [
            ScreenRecord(
                id=r["id"],
                multiplex_id=r["multiplex_id"],
                name=r["name"],
                capacity=r["capacity"],
                created_at=_parse_dt(r["created_at"]),
            ) for r in rows
        ]

    def create_show(
        self,
        *,
        movie_id: str,
        screen_id: str,
        start_time: datetime,
        end_time: datetime,
        base_price_cents: int,
        now: datetime,
    ) -> ShowRecord:
        show = ShowRecord(
            id=str(uuid.uuid4()),
            movie_id=movie_id,
            screen_id=screen_id,
            start_time=start_time,
            end_time=end_time,
            base_price_cents=base_price_cents,
            created_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO shows (id, movie_id, screen_id, start_time, end_time, base_price_cents, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (show.id, show.movie_id, show.screen_id, show.start_time.isoformat(), show.end_time.isoformat(), show.base_price_cents, show.created_at.isoformat()),
                )
        return show

    def get_show_by_id(self, show_id: str) -> ShowRecord | None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM shows WHERE id = %s", (show_id,))
                row = cursor.fetchone()
        if not row:
            return None
        return ShowRecord(
            id=row["id"], movie_id=row["movie_id"], screen_id=row["screen_id"], start_time=_parse_dt(row["start_time"]), end_time=_parse_dt(row["end_time"]), base_price_cents=row["base_price_cents"], created_at=_parse_dt(row["created_at"])
        )

    def list_all_shows(self) -> list[dict]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT s.*, m.title as movie_title, sc.name as screen_name, mx.name as multiplex_name
                    FROM shows s
                    JOIN movies m ON s.movie_id = m.id
                    JOIN screens sc ON s.screen_id = sc.id
                    JOIN multiplexes mx ON sc.multiplex_id = mx.id
                    ORDER BY s.start_time ASC
                """)
                return cursor.fetchall()
                
    def list_shows_by_owner(self, owner_id: str) -> list[dict]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT s.*, m.title as movie_title, sc.name as screen_name, mx.name as multiplex_name
                    FROM shows s
                    JOIN movies m ON s.movie_id = m.id
                    JOIN screens sc ON s.screen_id = sc.id
                    JOIN multiplexes mx ON sc.multiplex_id = mx.id
                    WHERE mx.owner_user_id = %s
                    ORDER BY s.start_time ASC
                """, (owner_id,))
                return cursor.fetchall()

    def create_booking(
        self,
        *,
        user_id: str,
        show_id: str,
        status: str,
        total_amount_cents: int,
        now: datetime,
    ) -> BookingRecord:
        booking = BookingRecord(
            id=str(uuid.uuid4()),
            user_id=user_id,
            show_id=show_id,
            status=status,
            total_amount_cents=total_amount_cents,
            created_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO bookings (id, user_id, show_id, status, total_amount_cents, created_at) VALUES (%s, %s, %s, %s, %s, %s)",
                    (booking.id, booking.user_id, booking.show_id, booking.status, booking.total_amount_cents, booking.created_at.isoformat()),
                )
        return booking
        
    def get_booking_by_id(self, booking_id: str) -> BookingRecord | None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM bookings WHERE id = %s", (booking_id,))
                row = cursor.fetchone()
        if not row:
            return None
        return BookingRecord(
            id=row["id"], user_id=row["user_id"], show_id=row["show_id"], status=row["status"], total_amount_cents=row["total_amount_cents"], created_at=_parse_dt(row["created_at"])
        )

    def update_booking_status(self, booking_id: str, status: str) -> None:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("UPDATE bookings SET status = %s WHERE id = %s", (status, booking_id))
                cursor.execute("UPDATE tickets SET status = %s WHERE booking_id = %s", (status, booking_id))

    def list_user_bookings(self, user_id: str) -> list[BookingRecord]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM bookings WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
                rows = cursor.fetchall()
        return [
            BookingRecord(
                id=r["id"], user_id=r["user_id"], show_id=r["show_id"], status=r["status"], total_amount_cents=r["total_amount_cents"], created_at=_parse_dt(r["created_at"])
            ) for r in rows
        ]

    def create_ticket(
        self,
        *,
        booking_id: str,
        show_id: str,
        seat_identifier: str,
        status: str,
        now: datetime,
    ) -> TicketRecord:
        ticket = TicketRecord(
            id=str(uuid.uuid4()),
            booking_id=booking_id,
            show_id=show_id,
            seat_identifier=seat_identifier,
            status=status,
            created_at=now,
        )
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO tickets (id, booking_id, show_id, seat_identifier, status, created_at) VALUES (%s, %s, %s, %s, %s, %s)",
                    (ticket.id, ticket.booking_id, ticket.show_id, ticket.seat_identifier, ticket.status, ticket.created_at.isoformat()),
                )
        return ticket

    def get_show_tickets(self, show_id: str) -> list[TicketRecord]:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM tickets WHERE show_id = %s", (show_id,))
                rows = cursor.fetchall()
        return [
            TicketRecord(
                id=r["id"], booking_id=r["booking_id"], show_id=r["show_id"], seat_identifier=r["seat_identifier"], status=r["status"], created_at=_parse_dt(r["created_at"])
            ) for r in rows
        ]

    def get_owner_stats(self, owner_user_id: str) -> dict:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        COUNT(b.id) as total_bookings,
                        COALESCE(SUM(b.total_amount_cents), 0) as total_revenue
                    FROM bookings b
                    JOIN shows s ON b.show_id = s.id
                    JOIN screens sc ON s.screen_id = sc.id
                    JOIN multiplexes mx ON sc.multiplex_id = mx.id
                    WHERE mx.owner_user_id = %s AND b.status = 'CONFIRMED'
                """, (owner_user_id,))
                stats = cursor.fetchone()
                
                cursor.execute("""
                    SELECT 
                        s.id as show_id, 
                        m.title, 
                        COUNT(t.id) as tickets_sold
                    FROM shows s
                    JOIN movies m ON s.movie_id = m.id
                    JOIN screens sc ON s.screen_id = sc.id
                    JOIN multiplexes mx ON sc.multiplex_id = mx.id
                    LEFT JOIN tickets t ON t.show_id = s.id AND t.status = 'CONFIRMED'
                    WHERE mx.owner_user_id = %s
                    GROUP BY s.id, m.title
                    ORDER BY tickets_sold DESC
                    LIMIT 5
                """, (owner_user_id,))
                top_shows = cursor.fetchall()
                
                return {
                    "total_bookings": stats["total_bookings"],
                    "total_revenue_cents": stats["total_revenue"],
                    "top_shows": top_shows
                }

    def get_admin_stats(self) -> dict:
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) as total_users FROM users WHERE role = 'USER'")
                total_users = cursor.fetchone()["total_users"]
                
                cursor.execute("SELECT COUNT(*) as total_owners FROM users WHERE role = 'MULTIPLEX_OWNER' AND approval_status = 'APPROVED'")
                total_owners = cursor.fetchone()["total_owners"]
                
                cursor.execute("""
                    SELECT 
                        COUNT(b.id) as total_bookings,
                        COALESCE(SUM(b.total_amount_cents), 0) as total_revenue
                    FROM bookings b
                    WHERE b.status = 'CONFIRMED'
                """)
                booking_stats = cursor.fetchone()
                
                cursor.execute("""
                    SELECT 
                        s.id as show_id, 
                        m.title, 
                        COUNT(t.id) as tickets_sold
                    FROM shows s
                    JOIN movies m ON s.movie_id = m.id
                    LEFT JOIN tickets t ON t.show_id = s.id AND t.status = 'CONFIRMED'
                    GROUP BY s.id, m.title
                    ORDER BY tickets_sold DESC
                    LIMIT 10
                """)
                top_shows = cursor.fetchall()
                
                return {
                    "total_end_users": total_users,
                    "total_active_owners": total_owners,
                    "total_platform_bookings": booking_stats["total_bookings"],
                    "total_platform_revenue_cents": booking_stats["total_revenue"],
                    "top_performing_shows": top_shows
                }

    @staticmethod
    def _user_from_row(row) -> User:
        return User(
            id=row["id"],
            identifier=row["identifier"],
            full_name=row["full_name"],
            role=Role(row["role"]),
            approval_status=ApprovalStatus(row["approval_status"]),
            password_hash=row["password_hash"],
            created_at=_parse_dt(row["created_at"]),
            updated_at=_parse_dt(row["updated_at"]),
        )

    @staticmethod
    def _otp_from_row(row) -> OtpChallenge:
        return OtpChallenge(
            identifier=row["identifier"],
            purpose=OtpPurpose(row["purpose"]),
            code=row["code"],
            full_name=row["full_name"],
            role=Role(row["role"]) if row["role"] else None,
            password_hash=row["password_hash"],
            attempts=row["attempts"],
            expires_at=_parse_dt(row["expires_at"]),
            resend_available_at=_parse_dt(row["resend_available_at"]),
            created_at=_parse_dt(row["created_at"]),
        )

    # ============================================================================
    # SEAT CONFIGURATION REPOSITORY METHODS (Task 3.1)
    # ============================================================================

    def create_seats(
        self,
        *,
        screen_id: str,
        seats: list[dict[str, any]]
    ) -> list[Seat]:
        """
        Create multiple seats in a transaction.
        
        Args:
            screen_id: The screen ID to create seats for
            seats: List of seat data with row_label, column_number, seat_type
            
        Returns:
            List of created Seat entities
            
        Raises:
            Exception: If transaction fails or constraint violations occur
        """
        created_seats = []
        
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                # Begin transaction
                cursor.execute("BEGIN")
                
                try:
                    for seat_data in seats:
                        seat_id = str(uuid.uuid4())
                        now = datetime.now(timezone.utc)
                        
                        cursor.execute(
                            """
                            INSERT INTO seats (
                                id, screen_id, row_label, column_number, seat_type, created_at
                            ) VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (
                                seat_id,
                                screen_id,
                                seat_data["row_label"],
                                seat_data["column_number"],
                                seat_data["seat_type"],
                                now,
                            ),
                        )
                        
                        created_seats.append(Seat(
                            id=seat_id,
                            screen_id=screen_id,
                            row_label=seat_data["row_label"],
                            column_number=seat_data["column_number"],
                            seat_type=SeatType(seat_data["seat_type"]),
                            created_at=now,
                        ))
                    
                    # Commit transaction
                    cursor.execute("COMMIT")
                    
                except Exception as e:
                    # Rollback on any error
                    cursor.execute("ROLLBACK")
                    raise e
                    
        return created_seats

    def get_screen_seats(self, *, screen_id: str) -> list[Seat]:
        """
        Get all seats for a screen, ordered by row_label and column_number.
        
        Args:
            screen_id: The screen ID to get seats for
            
        Returns:
            List of Seat entities ordered by row_label ASC, column_number ASC
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT * FROM seats 
                    WHERE screen_id = %s 
                    ORDER BY row_label ASC, column_number ASC
                    """,
                    (screen_id,)
                )
                rows = cursor.fetchall()
        
        return [self._seat_from_row(row) for row in rows]

    def get_seat_by_id(self, *, seat_id: str) -> Seat | None:
        """Get a single seat by id."""
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM seats WHERE id = %s", (seat_id,))
                row = cursor.fetchone()

        if not row:
            return None
        return self._seat_from_row(row)

    def update_seat_type(
        self,
        *,
        seat_id: str,
        seat_type: str
    ) -> Seat:
        """
        Update seat type for a specific seat.
        
        Args:
            seat_id: The seat ID to update
            seat_type: New seat type (REGULAR, PREMIUM, VIP)
            
        Returns:
            Updated Seat entity
            
        Raises:
            Exception: If seat not found or update fails
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE seats SET seat_type = %s WHERE id = %s",
                    (seat_type, seat_id)
                )
                
                if cursor.rowcount == 0:
                    raise ValueError(f"Seat with id {seat_id} not found")
                
                # Fetch updated seat
                cursor.execute("SELECT * FROM seats WHERE id = %s", (seat_id,))
                row = cursor.fetchone()
                
        return self._seat_from_row(row)

    def delete_seat(self, *, seat_id: str) -> None:
        """
        Delete a seat if no future bookings exist.
        
        Args:
            seat_id: The seat ID to delete
            
        Raises:
            ValueError: If seat has future bookings or seat not found
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                # Check if seat has future bookings
                if self.check_seat_has_future_bookings(seat_id=seat_id):
                    raise ValueError("Seat has future bookings and cannot be deleted")
                
                cursor.execute("DELETE FROM seats WHERE id = %s", (seat_id,))
                
                if cursor.rowcount == 0:
                    raise ValueError(f"Seat with id {seat_id} not found")

    def check_screen_has_future_bookings(self, *, screen_id: str) -> bool:
        """
        Check if any seat in a screen has future bookings/locks.
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) as count
                    FROM seat_shows ss
                    JOIN seats st ON ss.seat_id = st.id
                    JOIN shows sh ON ss.show_id = sh.id
                    WHERE st.screen_id = %s
                      AND sh.start_time::timestamp with time zone > NOW()
                      AND ss.status IN ('LOCKED', 'BOOKED')
                    """,
                    (screen_id,),
                )
                result = cursor.fetchone()

        return result["count"] > 0

    def delete_screen_seats(self, *, screen_id: str) -> int:
        """
        Delete all seats for a screen. Returns deleted count.
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM seats WHERE screen_id = %s", (screen_id,))
                deleted_count = cursor.rowcount

        return deleted_count

    def check_seat_has_future_bookings(
        self,
        *,
        seat_id: str
    ) -> bool:
        """
        Check if a seat has future bookings (SeatShow records for future shows).
        
        Args:
            seat_id: The seat ID to check
            
        Returns:
            True if seat has future bookings, False otherwise
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) as count
                    FROM seat_shows ss
                    JOIN shows s ON ss.show_id = s.id
                    WHERE ss.seat_id = %s 
                      AND s.start_time::timestamp with time zone > NOW()
                      AND ss.status IN ('LOCKED', 'BOOKED')
                    """,
                    (seat_id,)
                )
                result = cursor.fetchone()
                
        return result["count"] > 0

    def upsert_seat_pricing(
        self,
        *,
        screen_id: str,
        seat_type: str,
        price_cents: int
    ) -> SeatPricing:
        """
        Insert or update seat pricing for a screen and seat type.
        
        Args:
            screen_id: The screen ID
            seat_type: The seat type (REGULAR, PREMIUM, VIP)
            price_cents: Price in cents
            
        Returns:
            SeatPricing entity
        """
        now = datetime.now()
        
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO seat_pricing (
                        id, screen_id, seat_type, price_cents, created_at, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (screen_id, seat_type) 
                    DO UPDATE SET 
                        price_cents = EXCLUDED.price_cents,
                        updated_at = EXCLUDED.updated_at
                    RETURNING *
                    """,
                    (
                        str(uuid.uuid4()),
                        screen_id,
                        seat_type,
                        price_cents,
                        now.isoformat(),
                        now.isoformat(),
                    ),
                )
                row = cursor.fetchone()
                
        return self._seat_pricing_from_row(row)

    def get_screen_pricing(
        self,
        *,
        screen_id: str
    ) -> list[SeatPricing]:
        """
        Get all pricing configurations for a screen.
        
        Args:
            screen_id: The screen ID
            
        Returns:
            List of SeatPricing entities
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM seat_pricing WHERE screen_id = %s ORDER BY seat_type",
                    (screen_id,)
                )
                rows = cursor.fetchall()
        
        return [self._seat_pricing_from_row(row) for row in rows]

    # ============================================================================
    # SEAT AVAILABILITY REPOSITORY METHODS (Task 3.2)
    # ============================================================================

    def initialize_seat_shows(
        self,
        *,
        show_id: str,
        screen_id: str
    ) -> int:
        """
        Initialize seat_shows for a new show using the database function.
        
        Creates SeatShow records for all seats in the screen with status AVAILABLE.
        
        Args:
            show_id: The show ID to initialize seats for
            screen_id: The screen ID containing the seats
            
        Returns:
            Number of seat_shows created
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT initialize_seat_shows_for_show(%s, %s) as count",
                    (show_id, screen_id)
                )
                result = cursor.fetchone()
                
        return result["count"]

    def get_show_seat_shows(
        self,
        *,
        show_id: str
    ) -> list[SeatShowWithDetails]:
        """
        Get all seat_shows for a show with seat details and pricing.
        
        Joins seat_shows with seats and seat_pricing tables to provide
        complete information needed for seat selection UI.
        
        Args:
            show_id: The show ID to get seat availability for
            
        Returns:
            List of SeatShowWithDetails entities with seat info and pricing
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT 
                        ss.id,
                        ss.show_id,
                        ss.seat_id,
                        ss.status,
                        ss.locked_by,
                        ss.lock_expires_at,
                        ss.created_at,
                        ss.updated_at,
                        s.row_label,
                        s.column_number,
                        s.seat_type,
                        COALESCE(sp.price_cents, 0) as price_cents
                    FROM seat_shows ss
                    JOIN seats s ON ss.seat_id = s.id
                    LEFT JOIN seat_pricing sp ON s.screen_id = sp.screen_id AND s.seat_type = sp.seat_type
                    WHERE ss.show_id = %s
                    ORDER BY s.row_label ASC, s.column_number ASC
                    """,
                    (show_id,)
                )
                rows = cursor.fetchall()
        
        return [self._seat_show_with_details_from_row(row) for row in rows]

    def get_availability_summary(
        self,
        *,
        show_id: str
    ) -> dict[str, int]:
        """
        Get aggregated availability statistics for a show.
        
        Provides counts of seats by status for dashboard and analytics.
        
        Args:
            show_id: The show ID to get summary for
            
        Returns:
            Dictionary with counts: total_seats, available, locked, booked
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT 
                        COUNT(*) as total_seats,
                        COUNT(CASE WHEN status = 'AVAILABLE' THEN 1 END) as available,
                        COUNT(CASE WHEN status = 'LOCKED' THEN 1 END) as locked,
                        COUNT(CASE WHEN status = 'BOOKED' THEN 1 END) as booked
                    FROM seat_shows
                    WHERE show_id = %s
                    """,
                    (show_id,)
                )
                result = cursor.fetchone()
                
        return {
            "total_seats": result["total_seats"],
            "available": result["available"],
            "locked": result["locked"],
            "booked": result["booked"]
        }

    @staticmethod
    def _seat_from_row(row) -> Seat:
        """Convert database row to Seat entity."""
        created_at = row["created_at"]
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        
        return Seat(
            id=row["id"],
            screen_id=row["screen_id"],
            row_label=row["row_label"],
            column_number=row["column_number"],
            seat_type=SeatType(row["seat_type"]),
            created_at=created_at,
        )

    @staticmethod
    def _seat_pricing_from_row(row) -> SeatPricing:
        """Convert database row to SeatPricing entity."""
        created_at = row["created_at"]
        updated_at = row["updated_at"]
        
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        if isinstance(updated_at, str):
            updated_at = _parse_dt(updated_at)
        
        return SeatPricing(
            id=row["id"],
            screen_id=row["screen_id"],
            seat_type=SeatType(row["seat_type"]),
            price_cents=row["price_cents"],
            created_at=created_at,
            updated_at=updated_at,
        )

    def lock_seats_atomic(
        self,
        *,
        show_id: str,
        seat_ids: list[str],
        user_id: str,
        lock_expires_at: datetime
    ) -> list[SeatShow]:
        """
        Lock seats atomically with SELECT FOR UPDATE.
        
        Uses database row-level locking to prevent race conditions.
        Validates all seats are AVAILABLE before locking any.
        
        Args:
            show_id: The show ID
            seat_ids: List of seat IDs to lock
            user_id: User ID requesting the lock
            lock_expires_at: When the lock expires
            
        Returns:
            List of locked SeatShow entities
            
        Raises:
            ValueError: If any seat is not available
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                # Begin transaction and acquire row-level locks
                cursor.execute("BEGIN")
                
                try:
                    # SELECT FOR UPDATE to acquire row-level locks
                    cursor.execute(
                        """
                        SELECT ss.*, s.row_label, s.column_number
                        FROM seat_shows ss
                        JOIN seats s ON ss.seat_id = s.id
                        WHERE ss.show_id = %s AND ss.seat_id = ANY(%s)
                        ORDER BY ss.seat_id
                        FOR UPDATE
                        """,
                        (show_id, seat_ids)
                    )
                    rows = cursor.fetchall()
                    
                    # Validate all seats exist
                    if len(rows) != len(seat_ids):
                        found_seat_ids = {row["seat_id"] for row in rows}
                        missing_seat_ids = set(seat_ids) - found_seat_ids
                        raise ValueError(f"Seats not found: {missing_seat_ids}")
                    
                    # Validate all seats are available
                    unavailable_seats = []
                    for row in rows:
                        if row["status"] != SeatStatus.AVAILABLE.value:
                            seat_identifier = f"{row['row_label']}{row['column_number']}"
                            unavailable_seats.append(seat_identifier)
                    
                    if unavailable_seats:
                        raise ValueError(f"Seats not available: {unavailable_seats}")
                    
                    # Update seats to LOCKED
                    cursor.execute(
                        """
                        UPDATE seat_shows
                        SET status = %s,
                            locked_by = %s,
                            lock_expires_at = %s,
                            updated_at = NOW()
                        WHERE show_id = %s AND seat_id = ANY(%s)
                        """,
                        (SeatStatus.LOCKED.value, user_id, lock_expires_at, show_id, seat_ids)
                    )
                    
                    # Fetch updated records
                    cursor.execute(
                        """
                        SELECT ss.*
                        FROM seat_shows ss
                        WHERE ss.show_id = %s AND ss.seat_id = ANY(%s)
                        ORDER BY ss.seat_id
                        """,
                        (show_id, seat_ids)
                    )
                    updated_rows = cursor.fetchall()
                    
                    cursor.execute("COMMIT")
                    
                    return [self._seat_show_from_row(row) for row in updated_rows]
                    
                except Exception:
                    cursor.execute("ROLLBACK")
                    raise

    def unlock_seats_atomic(
        self,
        *,
        show_id: str,
        seat_ids: list[str],
        user_id: str
    ) -> list[SeatShow]:
        """
        Unlock seats atomically with validation.
        
        Validates seats are locked by the requesting user before unlocking.
        
        Args:
            show_id: The show ID
            seat_ids: List of seat IDs to unlock
            user_id: User ID requesting the unlock
            
        Returns:
            List of unlocked SeatShow entities
            
        Raises:
            ValueError: If any seat is not locked by the user
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("BEGIN")
                
                try:
                    # SELECT FOR UPDATE to acquire row-level locks
                    cursor.execute(
                        """
                        SELECT ss.*, s.row_label, s.column_number
                        FROM seat_shows ss
                        JOIN seats s ON ss.seat_id = s.id
                        WHERE ss.show_id = %s AND ss.seat_id = ANY(%s)
                        ORDER BY ss.seat_id
                        FOR UPDATE
                        """,
                        (show_id, seat_ids)
                    )
                    rows = cursor.fetchall()
                    
                    # Validate all seats exist
                    if len(rows) != len(seat_ids):
                        found_seat_ids = {row["seat_id"] for row in rows}
                        missing_seat_ids = set(seat_ids) - found_seat_ids
                        raise ValueError(f"Seats not found: {missing_seat_ids}")
                    
                    # Validate all seats are locked by the user
                    invalid_seats = []
                    for row in rows:
                        seat_identifier = f"{row['row_label']}{row['column_number']}"
                        if row["status"] != SeatStatus.LOCKED.value:
                            invalid_seats.append(f"{seat_identifier} (not locked)")
                        elif row["locked_by"] != user_id:
                            invalid_seats.append(f"{seat_identifier} (locked by another user)")
                    
                    if invalid_seats:
                        raise ValueError(f"Cannot unlock seats: {invalid_seats}")
                    
                    # Update seats to AVAILABLE
                    cursor.execute(
                        """
                        UPDATE seat_shows
                        SET status = %s,
                            locked_by = NULL,
                            lock_expires_at = NULL,
                            updated_at = NOW()
                        WHERE show_id = %s AND seat_id = ANY(%s)
                        """,
                        (SeatStatus.AVAILABLE.value, show_id, seat_ids)
                    )
                    
                    # Fetch updated records
                    cursor.execute(
                        """
                        SELECT ss.*
                        FROM seat_shows ss
                        WHERE ss.show_id = %s AND ss.seat_id = ANY(%s)
                        ORDER BY ss.seat_id
                        """,
                        (show_id, seat_ids)
                    )
                    updated_rows = cursor.fetchall()
                    
                    cursor.execute("COMMIT")
                    
                    return [self._seat_show_from_row(row) for row in updated_rows]
                    
                except Exception:
                    cursor.execute("ROLLBACK")
                    raise

    def release_seats_atomic(
        self,
        *,
        seat_show_ids: list[str],
    ) -> None:
        """Update seat_shows to AVAILABLE atomically for cancellation."""
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("BEGIN")
                try:
                    cursor.execute(
                        """
                        UPDATE seat_shows
                        SET status = %s,
                            locked_by = NULL,
                            lock_expires_at = NULL,
                            updated_at = NOW()
                        WHERE id = ANY(%s)
                        """,
                        ('AVAILABLE', seat_show_ids)
                    )
                    cursor.execute("COMMIT")
                except Exception:
                    cursor.execute("ROLLBACK")
                    raise

    def book_seats_atomic(
        self,
        *,
        seat_show_ids: list[str],
        user_id: str
    ) -> list[SeatShow]:
        """
        Update seat_shows to BOOKED atomically for booking confirmation.
        
        Validates seats are locked by the requesting user and locks haven't expired.
        
        Args:
            seat_show_ids: List of seat_show IDs to book
            user_id: User ID confirming the booking
            
        Returns:
            List of booked SeatShow entities
            
        Raises:
            ValueError: If any seat is not locked by the user or lock has expired
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("BEGIN")
                
                try:
                    # SELECT FOR UPDATE to acquire row-level locks
                    cursor.execute(
                        """
                        SELECT ss.*, s.row_label, s.column_number
                        FROM seat_shows ss
                        JOIN seats s ON ss.seat_id = s.id
                        WHERE ss.id = ANY(%s)
                        ORDER BY ss.id
                        FOR UPDATE
                        """,
                        (seat_show_ids,)
                    )
                    rows = cursor.fetchall()
                    
                    # Validate all seat_shows exist
                    if len(rows) != len(seat_show_ids):
                        found_ids = {row["id"] for row in rows}
                        missing_ids = set(seat_show_ids) - found_ids
                        raise ValueError(f"SeatShows not found: {missing_ids}")
                    
                    # Validate all seats are locked by the user and not expired
                    invalid_seats = []
                    current_time = datetime.now()
                    
                    for row in rows:
                        seat_identifier = f"{row['row_label']}{row['column_number']}"
                        
                        if row["status"] != SeatStatus.LOCKED.value:
                            invalid_seats.append(f"{seat_identifier} (not locked)")
                        elif row["locked_by"] != user_id:
                            invalid_seats.append(f"{seat_identifier} (locked by another user)")
                        elif row["lock_expires_at"] and row["lock_expires_at"] < current_time:
                            invalid_seats.append(f"{seat_identifier} (lock expired)")
                    
                    if invalid_seats:
                        raise ValueError(f"Cannot book seats: {invalid_seats}")
                    
                    # Update seats to BOOKED
                    cursor.execute(
                        """
                        UPDATE seat_shows
                        SET status = %s,
                            locked_by = NULL,
                            lock_expires_at = NULL,
                            updated_at = NOW()
                        WHERE id = ANY(%s)
                        """,
                        (SeatStatus.BOOKED.value, seat_show_ids)
                    )
                    
                    # Fetch updated records
                    cursor.execute(
                        """
                        SELECT ss.*
                        FROM seat_shows ss
                        WHERE ss.id = ANY(%s)
                        ORDER BY ss.id
                        """,
                        (seat_show_ids,)
                    )
                    updated_rows = cursor.fetchall()
                    
                    cursor.execute("COMMIT")
                    
                    return [self._seat_show_from_row(row) for row in updated_rows]
                    
                except Exception:
                    cursor.execute("ROLLBACK")
                    raise

    def release_expired_locks(self) -> list[SeatShowWithDetails]:
        """
        Release all expired seat locks using the database function.
        
        Returns list of released seat_shows with details for WebSocket broadcasting.
        
        Returns:
            List of SeatShowWithDetails that were released
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                # Get expired locks before releasing them
                cursor.execute(
                    """
                    SELECT ss.*, s.row_label, s.column_number, s.seat_type,
                           COALESCE(sp.price_cents, 0) as price_cents
                    FROM seat_shows ss
                    JOIN seats s ON ss.seat_id = s.id
                    LEFT JOIN seat_pricing sp ON s.screen_id = sp.screen_id AND s.seat_type = sp.seat_type
                    WHERE ss.status = %s AND ss.lock_expires_at < NOW()
                    ORDER BY ss.show_id, s.row_label, s.column_number
                    """,
                    (SeatStatus.LOCKED.value,)
                )
                expired_locks = cursor.fetchall()
                
                if not expired_locks:
                    return []
                
                # Call the database function to release expired locks
                cursor.execute("SELECT release_expired_locks()")
                released_count = cursor.fetchone()["release_expired_locks"]
                
                # Return the expired locks for broadcasting
                return [self._seat_show_with_details_from_row(row) for row in expired_locks]

    # ========================================================================
    # BOOKING OPERATIONS
    # ========================================================================

    def create_booking(
        self,
        *,
        user_id: str,
        show_id: str,
        total_amount_cents: int,
        status: str = "PENDING"
    ) -> Booking:
        """
        Create a booking record.
        
        Requirements: 5.3, 18.1-18.5
        """
        from app.core.enums import BookingStatus
        
        booking_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO bookings (
                        id, user_id, show_id, status, total_amount_cents,
                        payment_reference, created_at, updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id, user_id, show_id, status, total_amount_cents,
                              payment_reference, created_at, updated_at
                    """,
                    (
                        booking_id,
                        user_id,
                        show_id,
                        status,
                        total_amount_cents,
                        None,  # payment_reference
                        now,
                        now,
                    ),
                )
                row = cursor.fetchone()
        
        return self._booking_from_row(row)

    def create_booking_seats(
        self,
        *,
        booking_id: str,
        seat_show_ids: list[str],
        prices: dict[str, int]
    ) -> list[BookingSeat]:
        """
        Create booking_seats records.
        
        Args:
            booking_id: The booking ID
            seat_show_ids: List of seat_show IDs to book
            prices: Dictionary mapping seat_show_id to price_cents
        
        Requirements: 5.4
        """
        now = datetime.now(timezone.utc)
        booking_seats = []
        
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                for seat_show_id in seat_show_ids:
                    booking_seat_id = str(uuid.uuid4())
                    price_cents = prices.get(seat_show_id, 0)
                    
                    cursor.execute(
                        """
                        INSERT INTO booking_seats (
                            id, booking_id, seat_show_id, price_cents, created_at
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id, booking_id, seat_show_id, price_cents, created_at
                        """,
                        (booking_seat_id, booking_id, seat_show_id, price_cents, now),
                    )
                    row = cursor.fetchone()
                    booking_seats.append(self._booking_seat_from_row(row))
        
        return booking_seats

    def update_booking_status(
        self,
        *,
        booking_id: str,
        status: str,
        payment_reference: str | None = None
    ) -> Booking:
        """
        Update booking status and optionally set payment reference.
        
        Requirements: 5.3, 18.2
        """
        now = datetime.now(timezone.utc)
        
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                if payment_reference:
                    cursor.execute(
                        """
                        UPDATE bookings
                        SET status = %s, payment_reference = %s, updated_at = %s
                        WHERE id = %s
                        RETURNING id, user_id, show_id, status, total_amount_cents,
                                  payment_reference, created_at, updated_at
                        """,
                        (status, payment_reference, now, booking_id),
                    )
                else:
                    cursor.execute(
                        """
                        UPDATE bookings
                        SET status = %s, updated_at = %s
                        WHERE id = %s
                        RETURNING id, user_id, show_id, status, total_amount_cents,
                                  payment_reference, created_at, updated_at
                        """,
                        (status, now, booking_id),
                    )
                row = cursor.fetchone()
        
        return self._booking_from_row(row)

    def get_booking(self, *, booking_id: str) -> Booking | None:
        """
        Get booking by ID.
        
        Requirements: 18.1-18.5
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, user_id, show_id, status, total_amount_cents,
                           payment_reference, created_at, updated_at
                    FROM bookings
                    WHERE id = %s
                    """,
                    (booking_id,),
                )
                row = cursor.fetchone()
        
        if not row:
            return None
        
        return self._booking_from_row(row)

    def get_booking_with_details(
        self,
        *,
        booking_id: str
    ) -> BookingWithDetails | None:
        """
        Get booking with seats and show details.
        
        Joins:
        - bookings
        - booking_seats
        - seat_shows
        - seats
        - shows
        - movies
        - screens
        
        Requirements: 18.1-18.5
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                # Get booking with show details
                cursor.execute(
                    """
                    SELECT 
                        b.id, b.user_id, b.show_id, b.status, b.total_amount_cents,
                        b.payment_reference, b.created_at, b.updated_at,
                        m.title as movie_title,
                        sc.name as screen_name,
                        sh.start_time
                    FROM bookings b
                    JOIN shows sh ON b.show_id = sh.id
                    JOIN movies m ON sh.movie_id = m.id
                    JOIN screens sc ON sh.screen_id = sc.id
                    WHERE b.id = %s
                    """,
                    (booking_id,),
                )
                booking_row = cursor.fetchone()
                
                if not booking_row:
                    return None
                
                # Get booked seats with details
                cursor.execute(
                    """
                    SELECT 
                        bs.seat_show_id,
                        bs.price_cents,
                        s.row_label,
                        s.column_number,
                        s.seat_type
                    FROM booking_seats bs
                    JOIN seat_shows ss ON bs.seat_show_id = ss.id
                    JOIN seats s ON ss.seat_id = s.id
                    WHERE bs.booking_id = %s
                    ORDER BY s.row_label, s.column_number
                    """,
                    (booking_id,),
                )
                seat_rows = cursor.fetchall()
        
        from app.db.entities import BookedSeatDetail
        
        seats = [
            BookedSeatDetail(
                seat_show_id=row["seat_show_id"],
                seat_identifier=f"{row['row_label']}{row['column_number']}",
                seat_type=SeatType(row["seat_type"]),
                price_cents=row["price_cents"],
                row_label=row["row_label"],
                column_number=row["column_number"],
            )
            for row in seat_rows
        ]
        
        return self._booking_with_details_from_row(booking_row, seats)

    def get_user_bookings(
        self,
        *,
        user_id: str,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0
    ) -> list[BookingWithDetails]:
        """
        Get user's bookings with pagination.
        
        Requirements: 18.1-18.5
        """
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                if status:
                    cursor.execute(
                        """
                        SELECT 
                            b.id, b.user_id, b.show_id, b.status, b.total_amount_cents,
                            b.payment_reference, b.created_at, b.updated_at,
                            m.title as movie_title,
                            sc.name as screen_name,
                            sh.start_time
                        FROM bookings b
                        JOIN shows sh ON b.show_id = sh.id
                        JOIN movies m ON sh.movie_id = m.id
                        JOIN screens sc ON sh.screen_id = sc.id
                        WHERE b.user_id = %s AND b.status = %s
                        ORDER BY b.created_at DESC
                        LIMIT %s OFFSET %s
                        """,
                        (user_id, status, limit, offset),
                    )
                else:
                    cursor.execute(
                        """
                        SELECT 
                            b.id, b.user_id, b.show_id, b.status, b.total_amount_cents,
                            b.payment_reference, b.created_at, b.updated_at,
                            m.title as movie_title,
                            sc.name as screen_name,
                            sh.start_time
                        FROM bookings b
                        JOIN shows sh ON b.show_id = sh.id
                        JOIN movies m ON sh.movie_id = m.id
                        JOIN screens sc ON sh.screen_id = sc.id
                        WHERE b.user_id = %s
                        ORDER BY b.created_at DESC
                        LIMIT %s OFFSET %s
                        """,
                        (user_id, limit, offset),
                    )
                booking_rows = cursor.fetchall()
                
                if not booking_rows:
                    return []
                
                # Get seats for all bookings
                booking_ids = [row["id"] for row in booking_rows]
                cursor.execute(
                    """
                    SELECT 
                        bs.booking_id,
                        bs.price_cents,
                        s.row_label,
                        s.column_number,
                        s.seat_type
                    FROM booking_seats bs
                    JOIN seat_shows ss ON bs.seat_show_id = ss.id
                    JOIN seats s ON ss.seat_id = s.id
                    WHERE bs.booking_id = ANY(%s)
                    ORDER BY bs.booking_id, s.row_label, s.column_number
                    """,
                    (booking_ids,),
                )
                seat_rows = cursor.fetchall()
        
        # Group seats by booking_id
        from app.db.entities import BookedSeatDetail
        seats_by_booking: dict[str, list[BookedSeatDetail]] = {}
        
        for row in seat_rows:
            booking_id = row["booking_id"]
            if booking_id not in seats_by_booking:
                seats_by_booking[booking_id] = []
            
            seats_by_booking[booking_id].append(
                BookedSeatDetail(
                    seat_identifier=f"{row['row_label']}{row['column_number']}",
                    seat_type=SeatType(row["seat_type"]),
                    price_cents=row["price_cents"],
                    row_label=row["row_label"],
                    column_number=row["column_number"],
                )
            )
        
        # Build BookingWithDetails objects
        bookings = []
        for booking_row in booking_rows:
            booking_id = booking_row["id"]
            seats = seats_by_booking.get(booking_id, [])
            bookings.append(self._booking_with_details_from_row(booking_row, seats))
        
        return bookings

    @staticmethod
    def _booking_from_row(row) -> Booking:
        """Convert database row to Booking entity."""
        from app.core.enums import BookingStatus
        
        created_at = row["created_at"]
        updated_at = row["updated_at"]
        
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        if isinstance(updated_at, str):
            updated_at = _parse_dt(updated_at)
        
        return Booking(
            id=row["id"],
            user_id=row["user_id"],
            show_id=row["show_id"],
            status=BookingStatus(row["status"]),
            total_amount_cents=row["total_amount_cents"],
            payment_reference=row["payment_reference"],
            created_at=created_at,
            updated_at=updated_at,
        )

    @staticmethod
    def _booking_seat_from_row(row) -> BookingSeat:
        """Convert database row to BookingSeat entity."""
        created_at = row["created_at"]
        
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        
        return BookingSeat(
            id=row["id"],
            booking_id=row["booking_id"],
            seat_show_id=row["seat_show_id"],
            price_cents=row["price_cents"],
            created_at=created_at,
        )

    @staticmethod
    def _booking_with_details_from_row(row, seats: list) -> BookingWithDetails:
        """Convert database row to BookingWithDetails entity."""
        from app.core.enums import BookingStatus
        from app.db.entities import BookingWithDetails
        
        created_at = row["created_at"]
        updated_at = row["updated_at"]
        start_time = row["start_time"]
        
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        if isinstance(updated_at, str):
            updated_at = _parse_dt(updated_at)
        if isinstance(start_time, str):
            start_time = _parse_dt(start_time)
        
        return BookingWithDetails(
            id=row["id"],
            user_id=row["user_id"],
            show_id=row["show_id"],
            status=BookingStatus(row["status"]),
            total_amount_cents=row["total_amount_cents"],
            payment_reference=row["payment_reference"],
            created_at=created_at,
            updated_at=updated_at,
            seats=seats,
            movie_title=row["movie_title"],
            screen_name=row["screen_name"],
            start_time=start_time,
        )

    @staticmethod
    def _seat_show_from_row(row) -> SeatShow:
        """Convert database row to SeatShow entity."""
        created_at = row["created_at"]
        updated_at = row["updated_at"]
        lock_expires_at = row["lock_expires_at"]
        
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        if isinstance(updated_at, str):
            updated_at = _parse_dt(updated_at)
        if isinstance(lock_expires_at, str):
            lock_expires_at = _parse_dt(lock_expires_at)
        
        return SeatShow(
            id=row["id"],
            show_id=row["show_id"],
            seat_id=row["seat_id"],
            status=SeatStatus(row["status"]),
            locked_by=row["locked_by"],
            lock_expires_at=lock_expires_at,
            created_at=created_at,
            updated_at=updated_at,
        )

    @staticmethod
    def _seat_show_with_details_from_row(row) -> SeatShowWithDetails:
        """Convert database row to SeatShowWithDetails entity."""
        created_at = row["created_at"]
        updated_at = row["updated_at"]
        lock_expires_at = row["lock_expires_at"]
        
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        if isinstance(updated_at, str):
            updated_at = _parse_dt(updated_at)
        if isinstance(lock_expires_at, str):
            lock_expires_at = _parse_dt(lock_expires_at)
        
        return SeatShowWithDetails(
            id=row["id"],
            show_id=row["show_id"],
            seat_id=row["seat_id"],
            status=SeatStatus(row["status"]),
            locked_by=row["locked_by"],
            lock_expires_at=lock_expires_at,
            row_label=row["row_label"],
            column_number=row["column_number"],
            seat_type=SeatType(row["seat_type"]),
            price_cents=row["price_cents"],
            created_at=created_at,
            updated_at=updated_at,
        )

    # ========================================================================
    # Audit Logging Methods
    # ========================================================================

    def create_audit_log(
        self,
        *,
        seat_show_id: str,
        user_id: str | None,
        action: str,
        previous_status: str | None,
        new_status: str | None,
        metadata: dict | None = None
    ) -> AuditLog:
        """
        Create an audit log entry for seat operations.
        
        Args:
            seat_show_id: ID of the seat_show being audited
            user_id: ID of the user performing the action (None for system actions)
            action: Action performed (LOCK, UNLOCK, BOOK, CANCEL, EXPIRE)
            previous_status: Previous seat status (None if not applicable)
            new_status: New seat status (None if not applicable)
            metadata: Additional context as JSON (optional)
            
        Returns:
            Created AuditLog entity
            
        Requirements: 26.1, 26.2, 26.3
        """
        import json
        
        # Convert metadata dict to JSON string if provided
        metadata_json = None
        if metadata is not None:
            metadata_json = json.dumps(metadata)
        
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO seat_audit_log (
                        seat_show_id,
                        user_id,
                        action,
                        previous_status,
                        new_status,
                        metadata
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id, seat_show_id, user_id, action, 
                              previous_status, new_status, metadata, created_at
                    """,
                    (
                        seat_show_id,
                        user_id,
                        action,
                        previous_status,
                        new_status,
                        metadata_json
                    )
                )
                row = cursor.fetchone()
        
        return self._audit_log_from_row(row)

    def query_audit_logs(
        self,
        *,
        show_id: str | None = None,
        user_id: str | None = None,
        action: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        page: int = 1,
        per_page: int = 50
    ) -> tuple[list[AuditLog], int]:
        """
        Query audit logs with filtering and pagination.
        
        Args:
            show_id: Filter by show ID (optional)
            user_id: Filter by user ID (optional)
            action: Filter by action type (optional)
            from_date: Filter logs from this date (optional)
            to_date: Filter logs until this date (optional)
            page: Page number (1-indexed)
            per_page: Number of results per page (max 100)
            
        Returns:
            Tuple of (list of AuditLog entities, total count)
            
        Requirements: 26.5
        """
        # Validate pagination parameters
        page = max(1, page)
        per_page = min(100, max(1, per_page))
        offset = (page - 1) * per_page
        
        # Build WHERE clause dynamically
        where_conditions = []
        params = []
        
        if show_id is not None:
            where_conditions.append("ss.show_id = %s")
            params.append(show_id)
        
        if user_id is not None:
            where_conditions.append("sal.user_id = %s")
            params.append(user_id)
        
        if action is not None:
            where_conditions.append("sal.action = %s")
            params.append(action)
        
        if from_date is not None:
            where_conditions.append("sal.created_at >= %s")
            params.append(from_date)
        
        if to_date is not None:
            where_conditions.append("sal.created_at <= %s")
            params.append(to_date)
        
        where_clause = ""
        if where_conditions:
            where_clause = "WHERE " + " AND ".join(where_conditions)
        
        with self.db.connect() as connection:
            with connection.cursor() as cursor:
                # Count total matching records
                count_query = f"""
                    SELECT COUNT(*)
                    FROM seat_audit_log sal
                    JOIN seat_shows ss ON sal.seat_show_id = ss.id
                    {where_clause}
                """
                
                cursor.execute(count_query, params)
                total_count = cursor.fetchone()["count"]
                
                # Fetch paginated results
                query = f"""
                    SELECT sal.id, sal.seat_show_id, sal.user_id, sal.action,
                           sal.previous_status, sal.new_status, sal.metadata, sal.created_at
                    FROM seat_audit_log sal
                    JOIN seat_shows ss ON sal.seat_show_id = ss.id
                    {where_clause}
                    ORDER BY sal.created_at DESC
                    LIMIT %s OFFSET %s
                """
                
                cursor.execute(query, params + [per_page, offset])
                rows = cursor.fetchall()
        
        audit_logs = [self._audit_log_from_row(row) for row in rows]
        
        return audit_logs, total_count

    @staticmethod
    def _audit_log_from_row(row) -> AuditLog:
        """Convert database row to AuditLog entity."""
        import json
        
        created_at = row["created_at"]
        if isinstance(created_at, str):
            created_at = _parse_dt(created_at)
        
        # Parse metadata JSON if present
        metadata = None
        if row["metadata"] is not None:
            if isinstance(row["metadata"], str):
                metadata = json.loads(row["metadata"])
            else:
                metadata = row["metadata"]
        
        return AuditLog(
            id=row["id"],
            seat_show_id=row["seat_show_id"],
            user_id=row["user_id"],
            action=row["action"],
            previous_status=row["previous_status"],
            new_status=row["new_status"],
            metadata=metadata,
            created_at=created_at,
        )
