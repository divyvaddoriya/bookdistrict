"""
Redis service for rate limiting and caching.
Task 9: Redis Service Implementation
Requirements: 16.1-16.4
"""

from __future__ import annotations

from datetime import timedelta
import redis
import logging

from app.core.security import utc_now

logger = logging.getLogger(__name__)


class RedisService:
    """
    Redis service for rate limiting, caching, and temporary data storage.
    
    Features:
    - Rate limiting with sliding window
    - Seat lock tracking (legacy, now using database)
    - Connection pooling and error handling
    
    Requirements: 16.1-16.4
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379/0") -> None:
        try:
            self.client = redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
            )
            # Test connection
            self.client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    def check_rate_limit(self, *, user_id: str, action: str, max_requests: int, window_seconds: int) -> bool:
        """
        Check if a user has exceeded the rate limit for an action.
        
        Uses Redis INCR with TTL for efficient rate limiting.
        
        Requirements: 16.1-16.4
        
        Args:
            user_id: The user ID
            action: The action being rate limited (e.g., "lock_seats")
            max_requests: Maximum requests allowed in the window
            window_seconds: Time window in seconds
            
        Returns:
            True if request is allowed, False if rate limit exceeded
        """
        key = f"rate_limit:{action}:{user_id}"
        
        try:
            # Increment counter
            current = self.client.incr(key)
            
            # Set TTL on first request
            if current == 1:
                self.client.expire(key, window_seconds)
            
            # Check if limit exceeded
            if current > max_requests:
                logger.warning(f"Rate limit exceeded for user {user_id} on action {action}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Rate limit check failed: {e}")
            # Fail open - allow request if Redis is down
            return True

    def get_rate_limit_remaining(self, *, user_id: str, action: str, max_requests: int) -> int:
        """
        Get remaining requests for a user action.
        
        Args:
            user_id: The user ID
            action: The action being rate limited
            max_requests: Maximum requests allowed
            
        Returns:
            Number of remaining requests
        """
        key = f"rate_limit:{action}:{user_id}"
        
        try:
            current = self.client.get(key)
            if current is None:
                return max_requests
            return max(0, max_requests - int(current))
        except Exception as e:
            logger.error(f"Failed to get rate limit remaining: {e}")
            return max_requests

    def reset_rate_limit(self, *, user_id: str, action: str):
        """
        Reset rate limit for a user action.
        
        Useful for testing or admin overrides.
        """
        key = f"rate_limit:{action}:{user_id}"
        try:
            self.client.delete(key)
        except Exception as e:
            logger.error(f"Failed to reset rate limit: {e}")

    # ========================================================================
    # LEGACY SEAT LOCK METHODS (Now using database, kept for compatibility)
    # ========================================================================

    def lock_seat(self, *, show_id: str, seat_id: str, user_id: str, ttl_seconds: int = 300) -> bool:
        """Lock a seat for a user. Returns True if lock was acquired, False if already locked."""
        key = f"lock:{show_id}:{seat_id}"
        # Use SET with NX (only if not exists) and EX (expiry)
        try:
            result = self.client.set(key, user_id, nx=True, ex=ttl_seconds)
            return result is not None
        except Exception as e:
            logger.error(f"Failed to lock seat: {e}")
            return False

    def unlock_seat(self, *, show_id: str, seat_id: str, user_id: str) -> bool:
        """Unlock a seat if it's locked by the given user. Returns True if unlocked."""
        key = f"lock:{show_id}:{seat_id}"
        try:
            current_owner = self.client.get(key)
            if current_owner == user_id:
                self.client.delete(key)
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to unlock seat: {e}")
            return False

    def get_seat_lock_owner(self, *, show_id: str, seat_id: str) -> str | None:
        """Get the user ID that has locked this seat, if any."""
        key = f"lock:{show_id}:{seat_id}"
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"Failed to get seat lock owner: {e}")
            return None

    def get_all_locked_seats(self, *, show_id: str) -> dict[str, str]:
        """Get all locked seats for a show as {seat_id: user_id}."""
        pattern = f"lock:{show_id}:*"
        try:
            keys = self.client.keys(pattern)
            result = {}
            for key in keys:
                seat_id = key.split(":")[-1]
                user_id = self.client.get(key)
                if user_id:
                    result[seat_id] = user_id
            return result
        except Exception as e:
            logger.error(f"Failed to get all locked seats: {e}")
            return {}

    def unlock_all_user_seats(self, *, show_id: str, user_id: str) -> int:
        """Unlock all seats locked by a user for a show. Returns count of unlocked seats."""
        pattern = f"lock:{show_id}:*"
        try:
            keys = self.client.keys(pattern)
            count = 0
            for key in keys:
                if self.client.get(key) == user_id:
                    self.client.delete(key)
                    count += 1
            return count
        except Exception as e:
            logger.error(f"Failed to unlock all user seats: {e}")
            return 0

    def extend_seat_lock(self, *, show_id: str, seat_id: str, user_id: str, ttl_seconds: int = 300) -> bool:
        """Extend the lock on a seat if it's owned by the user. Returns True if extended."""
        key = f"lock:{show_id}:{seat_id}"
        try:
            current_owner = self.client.get(key)
            if current_owner == user_id:
                self.client.expire(key, ttl_seconds)
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to extend seat lock: {e}")
            return False

    # ========================================================================
    # CACHING METHODS
    # ========================================================================

    def cache_set(self, key: str, value: str, ttl_seconds: int = 300):
        """
        Set a cache value with TTL.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl_seconds: Time to live in seconds
        """
        try:
            self.client.setex(key, ttl_seconds, value)
        except Exception as e:
            logger.error(f"Failed to set cache: {e}")

    def cache_get(self, key: str) -> str | None:
        """
        Get a cache value.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found
        """
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"Failed to get cache: {e}")
            return None

    def cache_delete(self, key: str):
        """
        Delete a cache value.
        
        Args:
            key: Cache key
        """
        try:
            self.client.delete(key)
        except Exception as e:
            logger.error(f"Failed to delete cache: {e}")

    def cache_exists(self, key: str) -> bool:
        """
        Check if a cache key exists.
        
        Args:
            key: Cache key
            
        Returns:
            True if key exists, False otherwise
        """
        try:
            return self.client.exists(key) > 0
        except Exception as e:
            logger.error(f"Failed to check cache existence: {e}")
            return False
