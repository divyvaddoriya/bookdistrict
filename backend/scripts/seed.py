"""
Seed script - populates the database with sample data for testing.
Run from the backend directory:
    python -m scripts.seed
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta, timezone
from app.core.config import load_settings
from app.core.security import hash_password, utc_now
from app.db.database import Database
from app.repositories.repository import Repository
from app.core.enums import Role, ApprovalStatus, SeatType
import uuid

def main():
    settings = load_settings()
    db = Database(settings.database_url)
    db.init_schema()
    repo = Repository(db)
    now = utc_now()

    print("==> Seeding users...")

    # Create owner user
    owner_email = "owner@bookdistrict.local"
    owner = repo.get_user_by_identifier(owner_email)
    if not owner:
        owner = repo.create_user(
            identifier=owner_email,
            full_name="PVR Cinema Owner",
            role=Role.MULTIPLEX_OWNER,
            approval_status=ApprovalStatus.APPROVED,
            password_hash=hash_password("Owner@123"),
            now=now,
        )
        print(f"   Created owner: {owner_email} / Owner@123")
    else:
        print(f"   Owner exists: {owner_email}")

    # Create end user
    user_email = "user@bookdistrict.local"
    end_user = repo.get_user_by_identifier(user_email)
    if not end_user:
        end_user = repo.create_user(
            identifier=user_email,
            full_name="Alex Johnson",
            role=Role.USER,
            approval_status=ApprovalStatus.APPROVED,
            password_hash=hash_password("User@123"),
            now=now,
        )
        print(f"   Created user: {user_email} / User@123")
    else:
        print(f"   User exists: {user_email}")

    print("==> Seeding movies...")
    existing_movies = repo.list_movies()
    if not existing_movies:
        movies_data = [
            ("Inception", 148, "English", "A thief who steals corporate secrets through dream-sharing technology."),
            ("RRR", 182, "Telugu", "A fictional story about two legendary Indian revolutionaries in the 1920s."),
            ("Interstellar", 169, "English", "A team of explorers travel through a wormhole in space."),
            ("Jawan", 169, "Hindi", "A vigilante with a unique ability takes on a dangerous adversary."),
            ("Oppenheimer", 180, "English", "The story of J. Robert Oppenheimer and the development of the atomic bomb."),
            ("Kalki 2898 AD", 181, "Telugu", "A futuristic retelling of ancient Indian mythology."),
        ]
        movies = []
        for title, dur, lang, desc in movies_data:
            m = repo.create_movie(title=title, duration_minutes=dur, language=lang, description=desc, now=now)
            movies.append(m)
            print(f"   Created movie: {title}")
    else:
        movies = existing_movies
        print(f"   {len(movies)} movies already exist, skipping.")

    print("==> Seeding multiplexes and screens...")
    existing_multiplexes = repo.list_multiplexes()
    if not existing_multiplexes:
        multiplex1 = repo.create_multiplex(owner_user_id=owner.id, name="PVR Cinemas - Mumbai", city="Mumbai", now=now)
        multiplex2 = repo.create_multiplex(owner_user_id=owner.id, name="INOX - Delhi", city="Delhi", now=now)
        print(f"   Created multiplexes: {multiplex1.name}, {multiplex2.name}")

        # Screens
        screen1 = repo.create_screen(multiplex_id=multiplex1.id, name="Screen 1 - Gold", capacity=120, now=now)
        screen2 = repo.create_screen(multiplex_id=multiplex1.id, name="Screen 2 - Silver", capacity=200, now=now)
        screen3 = repo.create_screen(multiplex_id=multiplex2.id, name="Screen A - IMAX", capacity=300, now=now)
        screen4 = repo.create_screen(multiplex_id=multiplex2.id, name="Screen B - 4DX", capacity=80, now=now)
        screens = [screen1, screen2, screen3, screen4]
        print(f"   Created 4 screens")
    else:
        print(f"   {len(existing_multiplexes)} multiplexes exist, skipping multiplex/screen seed.")
        # Still need screen references for shows
        screens = []
        for mx in existing_multiplexes:
            screens.extend(repo.list_screens_by_multiplex(mx.id))

    print("==> Seeding seat configurations...")
    for screen in screens:
        screen_seats = repo.get_screen_seats(screen_id=screen.id)
        if not screen_seats:
            row_labels = ["A", "B", "C", "D", "E", "F", "G", "H"]
            column_count = max(6, min(20, screen.capacity // len(row_labels)))
            seats_to_create = []
            for row_label in row_labels:
                for column_number in range(1, column_count + 1):
                    seats_to_create.append(
                        {
                            "row_label": row_label,
                            "column_number": column_number,
                            "seat_type": SeatType.REGULAR,
                        }
                    )

            repo.create_seats(screen_id=screen.id, seats=seats_to_create)
            print(f"   Created {len(seats_to_create)} seats for {screen.name}")
        else:
            print(f"   Seats already exist for {screen.name}")

        # Ensure pricing exists for all seat types
        repo.upsert_seat_pricing(
            screen_id=screen.id,
            seat_type=SeatType.REGULAR,
            price_cents=20000,
        )
        repo.upsert_seat_pricing(
            screen_id=screen.id,
            seat_type=SeatType.PREMIUM,
            price_cents=30000,
        )
        repo.upsert_seat_pricing(
            screen_id=screen.id,
            seat_type=SeatType.VIP,
            price_cents=50000,
        )

    print("==> Seeding shows...")
    existing_shows = repo.list_all_shows()
    if not existing_shows and screens:
        base = now + timedelta(days=1)
        show_data = [
            (movies[0].id, screens[0].id, base.replace(hour=10, minute=0), base.replace(hour=12, minute=28), 32000),
            (movies[0].id, screens[0].id, base.replace(hour=15, minute=0), base.replace(hour=17, minute=28), 35000),
            (movies[1].id, screens[1].id, base.replace(hour=11, minute=0), base.replace(hour=14, minute=2), 28000),
            (movies[2].id, screens[2].id, base.replace(hour=18, minute=0), base.replace(hour=20, minute=49), 55000),
            (movies[3].id, screens[3].id, base.replace(hour=9, minute=0), base.replace(hour=11, minute=49), 22000),
            (movies[4].id, screens[0].id, (base + timedelta(days=1)).replace(hour=14, minute=0), (base + timedelta(days=1)).replace(hour=17, minute=0), 40000),
            (movies[5].id, screens[2].id, (base + timedelta(days=1)).replace(hour=19, minute=0), (base + timedelta(days=1)).replace(hour=22, minute=1), 48000),
        ]
        for movie_id, screen_id, start, end, price in show_data:
            repo.create_show(movie_id=movie_id, screen_id=screen_id, start_time=start, end_time=end, base_price_cents=price, now=now)
        print(f"   Created {len(show_data)} shows")
    else:
        print(f"   Shows already exist, skipping.")

    print("==> Ensuring show seat availability mappings...")
    all_shows = repo.list_all_shows()
    initialized_count = 0
    for show in all_shows:
        existing_seat_shows = repo.get_show_seat_shows(show_id=show["id"])
        if not existing_seat_shows:
            screen_seats = repo.get_screen_seats(screen_id=show["screen_id"])
            if screen_seats:
                repo.initialize_seat_shows(show_id=show["id"], screen_id=show["screen_id"])
                initialized_count += 1
    print(f"   Initialized seat availability for {initialized_count} show(s)")

    print("\nSeed complete!")
    print("\n📋 Test Accounts:")
    print("   Admin:  admin@bookdistrict.local / AdminPass123")
    print("   Owner:  owner@bookdistrict.local / Owner@123")
    print("   User:   user@bookdistrict.local / User@123")

if __name__ == "__main__":
    main()
