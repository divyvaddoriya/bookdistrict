#!/usr/bin/env python3
"""
Verification script for the Complete Seat Booking System database schema.
This script validates that all tables, indexes, triggers, functions, and constraints
are properly created and working as expected.
"""

import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).resolve().parents[1]
sys.path.append(str(backend_dir))

from app.db.database import Database
from app.core.config import load_settings


def verify_tables(cursor):
    """Verify all expected tables exist"""
    print('📋 Verifying tables...')
    
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """)
    tables = [row['table_name'] for row in cursor.fetchall()]
    
    expected_tables = [
        'users', 'otp_challenges', 'events', 'multiplexes', 'movies', 
        'screens', 'shows', 'seats', 'seat_shows', 'bookings', 
        'booking_seats', 'seat_pricing', 'seat_audit_log', 'tickets'
    ]
    
    missing_tables = set(expected_tables) - set(tables)
    if missing_tables:
        print(f'  ❌ Missing tables: {missing_tables}')
        return False
    
    print(f'  ✅ All {len(expected_tables)} expected tables present')
    return True


def verify_indexes(cursor):
    """Verify all expected indexes exist"""
    print('📊 Verifying indexes...')
    
    cursor.execute("""
        SELECT indexname 
        FROM pg_indexes 
        WHERE schemaname = 'public' 
        AND indexname LIKE 'idx_%'
        ORDER BY indexname;
    """)
    indexes = [row['indexname'] for row in cursor.fetchall()]
    
    expected_indexes = [
        'idx_seats_screen_id', 'idx_seats_screen_type',
        'idx_seat_shows_show_status', 'idx_seat_shows_show_seat',
        'idx_seat_shows_lock_expiry', 'idx_seat_shows_locked_by',
        'idx_bookings_user_id', 'idx_bookings_show_id',
        'idx_bookings_status', 'idx_bookings_user_status',
        'idx_booking_seats_booking_id', 'idx_booking_seats_seat_show_id',
        'idx_seat_pricing_screen_id', 'idx_audit_log_seat_show',
        'idx_audit_log_user', 'idx_audit_log_created_at', 'idx_audit_log_action'
    ]
    
    missing_indexes = set(expected_indexes) - set(indexes)
    if missing_indexes:
        print(f'  ❌ Missing indexes: {missing_indexes}')
        return False
    
    print(f'  ✅ All {len(expected_indexes)} expected indexes present')
    return True


def verify_functions(cursor):
    """Verify all expected functions exist"""
    print('🔧 Verifying functions...')
    
    cursor.execute("""
        SELECT routine_name 
        FROM information_schema.routines 
        WHERE routine_schema = 'public' 
        AND routine_type = 'FUNCTION'
        ORDER BY routine_name;
    """)
    functions = [row['routine_name'] for row in cursor.fetchall()]
    
    expected_functions = [
        'initialize_seat_shows_for_show',
        'release_expired_locks',
        'update_updated_at_column'
    ]
    
    missing_functions = set(expected_functions) - set(functions)
    if missing_functions:
        print(f'  ❌ Missing functions: {missing_functions}')
        return False
    
    print(f'  ✅ All {len(expected_functions)} expected functions present')
    return True


def verify_triggers(cursor):
    """Verify all expected triggers exist"""
    print('⚡ Verifying triggers...')
    
    cursor.execute("""
        SELECT trigger_name 
        FROM information_schema.triggers 
        WHERE trigger_schema = 'public'
        ORDER BY trigger_name;
    """)
    triggers = [row['trigger_name'] for row in cursor.fetchall()]
    
    expected_triggers = [
        'update_seat_shows_updated_at',
        'update_bookings_updated_at', 
        'update_seat_pricing_updated_at'
    ]
    
    missing_triggers = set(expected_triggers) - set(triggers)
    if missing_triggers:
        print(f'  ❌ Missing triggers: {missing_triggers}')
        return False
    
    print(f'  ✅ All {len(expected_triggers)} expected triggers present')
    return True


def verify_constraints(cursor):
    """Verify key constraints exist"""
    print('🔒 Verifying constraints...')
    
    cursor.execute("""
        SELECT constraint_name, table_name, constraint_type
        FROM information_schema.table_constraints 
        WHERE table_schema = 'public' 
        AND constraint_type IN ('UNIQUE', 'CHECK', 'FOREIGN KEY')
        ORDER BY table_name, constraint_name;
    """)
    constraints = cursor.fetchall()
    
    # Check for key unique constraints
    constraint_names = [c['constraint_name'] for c in constraints]
    
    expected_unique_constraints = [
        'unique_seat_position',
        'unique_seat_per_show', 
        'unique_seat_show_booking',
        'unique_screen_seat_type_pricing'
    ]
    
    missing_constraints = set(expected_unique_constraints) - set(constraint_names)
    if missing_constraints:
        print(f'  ❌ Missing unique constraints: {missing_constraints}')
        return False
    
    print(f'  ✅ All key unique constraints present')
    return True


def test_helper_functions(cursor):
    """Test that helper functions work correctly"""
    print('🧪 Testing helper functions...')
    
    try:
        # Use existing test data if available, otherwise skip function testing
        cursor.execute("SELECT id FROM shows LIMIT 1;")
        show_result = cursor.fetchone()
        
        cursor.execute("SELECT id FROM screens LIMIT 1;")
        screen_result = cursor.fetchone()
        
        if show_result and screen_result:
            show_id = show_result['id']
            screen_id = screen_result['id']
            
            # Test initialize_seat_shows_for_show function
            cursor.execute("SELECT initialize_seat_shows_for_show(%s, %s);", (show_id, screen_id))
            result = cursor.fetchone()
            if result and 'initialize_seat_shows_for_show' in result:
                print('  ✅ initialize_seat_shows_for_show function working')
            else:
                print('  ❌ initialize_seat_shows_for_show function not working')
                return False
        else:
            print('  ⚠️ Skipping initialize_seat_shows_for_show test - no test data available')
        
        # Test release_expired_locks function (this doesn't need test data)
        cursor.execute("SELECT release_expired_locks();")
        result = cursor.fetchone()
        if result and 'release_expired_locks' in result:
            print('  ✅ release_expired_locks function working')
        else:
            print('  ❌ release_expired_locks function not working')
            return False
        
        return True
        
    except Exception as e:
        print(f'  ❌ Error testing functions: {e}')
        return False


def main():
    """Main verification function"""
    print('🚀 Starting Complete Seat Booking System database schema verification...\n')
    
    try:
        settings = load_settings()
        db = Database(settings.database_url)
        
        # Initialize schema first
        print('🔧 Initializing database schema...')
        db.init_schema()
        print('  ✅ Schema initialization completed\n')
        
        all_passed = True
        
        with db.connect() as conn:
            with conn.cursor() as cursor:
                # Run all verification tests
                all_passed &= verify_tables(cursor)
                all_passed &= verify_indexes(cursor)
                all_passed &= verify_functions(cursor)
                all_passed &= verify_triggers(cursor)
                all_passed &= verify_constraints(cursor)
                all_passed &= test_helper_functions(cursor)
        
        print('\n' + '='*60)
        if all_passed:
            print('🎉 ALL VERIFICATION TESTS PASSED!')
            print('✅ Complete Seat Booking System database schema is properly configured')
            print('\nThe following components are ready:')
            print('  • 6 seat booking tables with proper relationships')
            print('  • 17 performance-optimized indexes')
            print('  • 3 automatic timestamp update triggers')
            print('  • 2 helper functions for seat management')
            print('  • All required constraints and validations')
        else:
            print('❌ SOME VERIFICATION TESTS FAILED!')
            print('Please check the error messages above and fix the issues.')
            sys.exit(1)
        
    except Exception as e:
        print(f'❌ Error during verification: {e}')
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()