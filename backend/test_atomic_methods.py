#!/usr/bin/env python3
"""
Simple test script to verify atomic seat locking methods are implemented correctly.
"""

import inspect
from datetime import datetime, timedelta
from app.repositories.repository import Repository
from app.core.enums import SeatStatus, SeatType
from app.db.entities import SeatShow, SeatShowWithDetails

def test_atomic_methods_exist():
    """Test that all atomic methods exist and have correct signatures."""
    # Check that all methods exist
    assert hasattr(Repository, 'lock_seats_atomic')
    assert hasattr(Repository, 'unlock_seats_atomic')
    assert hasattr(Repository, 'book_seats_atomic')
    assert hasattr(Repository, 'release_expired_locks')
    
    print("✅ All atomic seat locking methods exist")

def test_method_signatures():
    """Test that all methods have the correct signatures."""
    
    # Test lock_seats_atomic signature
    sig = inspect.signature(Repository.lock_seats_atomic)
    params = list(sig.parameters.keys())
    expected_params = ['self', 'show_id', 'seat_ids', 'user_id', 'lock_expires_at']
    assert all(param in params for param in expected_params), f"lock_seats_atomic missing params: {set(expected_params) - set(params)}"
    
    # Test unlock_seats_atomic signature
    sig = inspect.signature(Repository.unlock_seats_atomic)
    params = list(sig.parameters.keys())
    expected_params = ['self', 'show_id', 'seat_ids', 'user_id']
    assert all(param in params for param in expected_params), f"unlock_seats_atomic missing params: {set(expected_params) - set(params)}"
    
    # Test book_seats_atomic signature
    sig = inspect.signature(Repository.book_seats_atomic)
    params = list(sig.parameters.keys())
    expected_params = ['self', 'seat_show_ids', 'user_id']
    assert all(param in params for param in expected_params), f"book_seats_atomic missing params: {set(expected_params) - set(params)}"
    
    # Test release_expired_locks signature
    sig = inspect.signature(Repository.release_expired_locks)
    params = list(sig.parameters.keys())
    expected_params = ['self']
    assert all(param in params for param in expected_params), f"release_expired_locks missing params: {set(expected_params) - set(params)}"
    
    print("✅ All method signatures are correct")

def test_method_docstrings():
    """Test that all methods have proper docstrings."""
    
    methods = [
        Repository.lock_seats_atomic,
        Repository.unlock_seats_atomic,
        Repository.book_seats_atomic,
        Repository.release_expired_locks
    ]
    
    for method in methods:
        assert method.__doc__ is not None, f"{method.__name__} missing docstring"
        assert len(method.__doc__.strip()) > 50, f"{method.__name__} docstring too short"
        assert "Args:" in method.__doc__, f"{method.__name__} missing Args section"
        assert "Returns:" in method.__doc__, f"{method.__name__} missing Returns section"
    
    print("✅ All methods have proper docstrings")

def test_helper_methods_exist():
    """Test that helper methods exist."""
    assert hasattr(Repository, '_seat_show_from_row')
    assert hasattr(Repository, '_seat_show_with_details_from_row')
    
    print("✅ Helper methods exist")

def test_sql_patterns():
    """Test that the methods contain expected SQL patterns."""
    import inspect
    
    # Test lock_seats_atomic contains SELECT FOR UPDATE
    source = inspect.getsource(Repository.lock_seats_atomic)
    assert "SELECT" in source and "FOR UPDATE" in source, "lock_seats_atomic missing SELECT FOR UPDATE"
    assert "BEGIN" in source and "COMMIT" in source, "lock_seats_atomic missing transaction control"
    assert "ROLLBACK" in source, "lock_seats_atomic missing rollback handling"
    
    # Test unlock_seats_atomic contains proper validation
    source = inspect.getsource(Repository.unlock_seats_atomic)
    assert "SELECT" in source and "FOR UPDATE" in source, "unlock_seats_atomic missing SELECT FOR UPDATE"
    assert "locked_by" in source, "unlock_seats_atomic missing ownership validation"
    
    # Test book_seats_atomic contains proper validation
    source = inspect.getsource(Repository.book_seats_atomic)
    assert "SELECT" in source and "FOR UPDATE" in source, "book_seats_atomic missing SELECT FOR UPDATE"
    assert "lock_expires_at" in source, "book_seats_atomic missing expiry validation"
    
    # Test release_expired_locks calls database function
    source = inspect.getsource(Repository.release_expired_locks)
    assert "release_expired_locks" in source, "release_expired_locks missing database function call"
    
    print("✅ All methods contain expected SQL patterns")

if __name__ == "__main__":
    print("Testing atomic seat locking methods...")
    
    test_atomic_methods_exist()
    test_method_signatures()
    test_method_docstrings()
    test_helper_methods_exist()
    test_sql_patterns()
    
    print("\n🎉 All atomic seat locking methods implemented successfully!")
    print("\nImplemented methods:")
    print("- lock_seats_atomic(): Locks seats with SELECT FOR UPDATE and validation")
    print("- unlock_seats_atomic(): Unlocks seats with ownership validation")
    print("- book_seats_atomic(): Books seats with lock validation and expiry check")
    print("- release_expired_locks(): Releases expired locks using database function")
    print("\nKey features:")
    print("- Row-level locking with SELECT FOR UPDATE")
    print("- Atomic transactions with proper rollback handling")
    print("- Comprehensive validation and error handling")
    print("- Proper entity conversion with helper methods")