"""
Redis cache utilities
"""

import json
import pickle
from typing import Any, Optional, Union
import redis.asyncio as redis
from redis.asyncio import Redis

from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)


class CacheService:
    """Redis cache service"""
    
    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self.redis_password = settings.REDIS_PASSWORD
        self._redis: Optional[Redis] = None
    
    async def get_redis(self) -> Redis:
        """Get Redis connection"""
        if self._redis is None:
            self._redis = redis.from_url(
                self.redis_url,
                password=self.redis_password,
                decode_responses=False  # We'll handle encoding ourselves
            )
        return self._redis
    
    async def close(self):
        """Close Redis connection"""
        if self._redis:
            await self._redis.close()
            self._redis = None
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            redis_client = await self.get_redis()
            value = await redis_client.get(key)
            if value is None:
                return None
            
            # Try to deserialize as JSON first, then pickle
            try:
                return json.loads(value.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError):
                return pickle.loads(value)
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {str(e)}")
            return None
    
    async def set(
        self,
        key: str,
        value: Any,
        expire: Optional[int] = None,
        use_json: bool = True
    ) -> bool:
        """Set value in cache"""
        try:
            redis_client = await self.get_redis()
            
            # Serialize value
            if use_json:
                try:
                    serialized_value = json.dumps(value).encode('utf-8')
                except (TypeError, ValueError):
                    # Fallback to pickle if JSON serialization fails
                    serialized_value = pickle.dumps(value)
            else:
                serialized_value = pickle.dumps(value)
            
            # Set with optional expiration
            if expire:
                await redis_client.setex(key, expire, serialized_value)
            else:
                await redis_client.set(key, serialized_value)
            
            return True
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            redis_client = await self.get_redis()
            result = await redis_client.delete(key)
            return result > 0
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {str(e)}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            redis_client = await self.get_redis()
            result = await redis_client.exists(key)
            return result > 0
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {str(e)}")
            return False
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for key"""
        try:
            redis_client = await self.get_redis()
            result = await redis_client.expire(key, seconds)
            return result
        except Exception as e:
            logger.error(f"Cache expire error for key {key}: {str(e)}")
            return False
    
    async def get_or_set(
        self,
        key: str,
        factory_func,
        expire: Optional[int] = None,
        use_json: bool = True
    ) -> Any:
        """Get value from cache or set it using factory function"""
        value = await self.get(key)
        if value is not None:
            return value
        
        # Generate value using factory function
        if callable(factory_func):
            value = await factory_func() if hasattr(factory_func, '__await__') else factory_func()
        else:
            value = factory_func
        
        # Set in cache
        await self.set(key, value, expire, use_json)
        return value
    
    async def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern"""
        try:
            redis_client = await self.get_redis()
            keys = await redis_client.keys(pattern)
            if keys:
                return await redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Cache clear pattern error for {pattern}: {str(e)}")
            return 0
    
    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment numeric value in cache"""
        try:
            redis_client = await self.get_redis()
            return await redis_client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Cache increment error for key {key}: {str(e)}")
            return None
    
    async def decrement(self, key: str, amount: int = 1) -> Optional[int]:
        """Decrement numeric value in cache"""
        try:
            redis_client = await self.get_redis()
            return await redis_client.decrby(key, amount)
        except Exception as e:
            logger.error(f"Cache decrement error for key {key}: {str(e)}")
            return None


# Create global cache service instance
cache_service = CacheService()


# Decorator for caching function results
def cache_result(key_prefix: str, expire: int = 3600, use_json: bool = True):
    """Decorator to cache function results"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            cached_result = await cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = await func(*args, **kwargs) if hasattr(func, '__await__') else func(*args, **kwargs)
            await cache_service.set(cache_key, result, expire, use_json)
            
            return result
        return wrapper
    return decorator
