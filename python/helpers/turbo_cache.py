"""
Turbo Cache - Hyper-Agent-Turbo Optimization Module
Provides intelligent caching for model responses and tool results
"""

from functools import wraps
from typing import Dict, Any, Optional, Callable, Tuple
import hashlib
import json
import time
import pickle
from pathlib import Path
from python.helpers.print_style import PrintStyle


class TurboCache:
    """LRU cache with TTL for model responses and tool results"""
    
    def __init__(
        self, 
        max_size: int = 1000, 
        ttl: int = 3600,
        persistent: bool = False,
        cache_dir: Optional[Path] = None
    ):
        """
        Initialize TurboCache
        
        Args:
            max_size: Maximum number of cached items
            ttl: Time-to-live in seconds
            persistent: Whether to persist cache to disk
            cache_dir: Directory for persistent cache
        """
        self.cache: Dict[str, Tuple[Any, float]] = {}
        self.max_size = max_size
        self.ttl = ttl
        self.persistent = persistent
        self.cache_dir = cache_dir or Path("./tmp/turbo_cache")
        
        # Statistics
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        
        if self.persistent:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            self._load_persistent_cache()
    
    def _hash_key(self, *args, **kwargs) -> str:
        """Generate cache key from arguments"""
        try:
            key_data = json.dumps(
                {"args": args, "kwargs": kwargs}, 
                sort_keys=True,
                default=str
            )
            return hashlib.sha256(key_data.encode()).hexdigest()
        except (TypeError, ValueError) as e:
            # Fallback for non-serializable objects
            key_str = f"{str(args)}_{str(kwargs)}"
            return hashlib.sha256(key_str.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired"""
        if key in self.cache:
            value, timestamp = self.cache[key]
            if time.time() - timestamp < self.ttl:
                self.hits += 1
                return value
            else:
                # Expired
                del self.cache[key]
                self.evictions += 1
        
        # Check persistent cache
        if self.persistent:
            persistent_value = self._load_from_disk(key)
            if persistent_value is not None:
                self.hits += 1
                return persistent_value
        
        self.misses += 1
        return None
    
    def set(self, key: str, value: Any):
        """Set cached value with timestamp"""
        # Evict oldest if at capacity
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]
            self.evictions += 1
        
        self.cache[key] = (value, time.time())
        
        # Persist to disk if enabled
        if self.persistent:
            self._save_to_disk(key, value)
    
    def clear(self):
        """Clear all cached items"""
        self.cache.clear()
        if self.persistent:
            for cache_file in self.cache_dir.glob("*.pkl"):
                cache_file.unlink()
        self.hits = 0
        self.misses = 0
        self.evictions = 0
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        total_requests = self.hits + self.misses
        hit_rate = self.hits / total_requests if total_requests > 0 else 0
        
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'hits': self.hits,
            'misses': self.misses,
            'evictions': self.evictions,
            'hit_rate': hit_rate,
            'total_requests': total_requests
        }
    
    def _save_to_disk(self, key: str, value: Any):
        """Save cache entry to disk"""
        try:
            cache_file = self.cache_dir / f"{key}.pkl"
            with open(cache_file, 'wb') as f:
                pickle.dump((value, time.time()), f)
        except Exception as e:
            PrintStyle.standard(f"⚠️ Failed to persist cache: {e}")
    
    def _load_from_disk(self, key: str) -> Optional[Any]:
        """Load cache entry from disk"""
        try:
            cache_file = self.cache_dir / f"{key}.pkl"
            if cache_file.exists():
                with open(cache_file, 'rb') as f:
                    value, timestamp = pickle.load(f)
                    if time.time() - timestamp < self.ttl:
                        # Load into memory cache
                        self.cache[key] = (value, timestamp)
                        return value
                    else:
                        # Expired, delete file
                        cache_file.unlink()
        except Exception as e:
            PrintStyle.standard(f"⚠️ Failed to load cache from disk: {e}")
        return None
    
    def _load_persistent_cache(self):
        """Load all persistent cache entries at startup"""
        if not self.cache_dir.exists():
            return
        
        loaded = 0
        for cache_file in self.cache_dir.glob("*.pkl"):
            try:
                with open(cache_file, 'rb') as f:
                    value, timestamp = pickle.load(f)
                    if time.time() - timestamp < self.ttl:
                        key = cache_file.stem
                        self.cache[key] = (value, timestamp)
                        loaded += 1
                    else:
                        # Expired, delete file
                        cache_file.unlink()
            except Exception:
                pass
        
        if loaded > 0:
            PrintStyle.standard(f"✅ Loaded {loaded} cached items from disk")


class ResponseCache:
    """Specialized cache for LLM responses"""
    
    def __init__(self, ttl: int = 3600, max_size: int = 500):
        self.cache = TurboCache(max_size=max_size, ttl=ttl, persistent=True)
    
    def get_response(self, model: str, messages: list, **kwargs) -> Optional[str]:
        """Get cached response for model and messages"""
        key = self.cache._hash_key(model, messages, **kwargs)
        return self.cache.get(key)
    
    def set_response(self, model: str, messages: list, response: str, **kwargs):
        """Cache response for model and messages"""
        key = self.cache._hash_key(model, messages, **kwargs)
        self.cache.set(key, response)


class ToolResultCache:
    """Specialized cache for tool execution results"""
    
    def __init__(self, ttl: int = 1800, max_size: int = 1000):
        self.cache = TurboCache(max_size=max_size, ttl=ttl, persistent=False)
    
    def get_result(self, tool_name: str, *args, **kwargs) -> Optional[Any]:
        """Get cached tool result"""
        key = self.cache._hash_key(tool_name, args, kwargs)
        return self.cache.get(key)
    
    def set_result(self, tool_name: str, result: Any, *args, **kwargs):
        """Cache tool result"""
        key = self.cache._hash_key(tool_name, args, kwargs)
        self.cache.set(key, result)


# Global cache instances
_response_cache: Optional[ResponseCache] = None
_tool_cache: Optional[ToolResultCache] = None


def get_response_cache() -> ResponseCache:
    """Get or create global response cache"""
    global _response_cache
    if _response_cache is None:
        _response_cache = ResponseCache()
    return _response_cache


def get_tool_cache() -> ToolResultCache:
    """Get or create global tool cache"""
    global _tool_cache
    if _tool_cache is None:
        _tool_cache = ToolResultCache()
    return _tool_cache


def cached_tool(ttl: int = 1800):
    """
    Decorator for caching tool results
    
    Usage:
        @cached_tool(ttl=3600)
        def my_expensive_tool(arg1, arg2):
            # ... expensive operation
            return result
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache = get_tool_cache()
            
            # Try to get from cache
            cached_result = cache.get_result(func.__name__, *args, **kwargs)
            if cached_result is not None:
                PrintStyle.standard(f"✅ Cache hit for {func.__name__}")
                return cached_result
            
            # Execute and cache
            result = func(*args, **kwargs)
            cache.set_result(func.__name__, result, *args, **kwargs)
            return result
        
        return wrapper
    return decorator


def print_cache_stats():
    """Print statistics for all caches"""
    response_cache = get_response_cache()
    tool_cache = get_tool_cache()
    
    PrintStyle.standard("\n📊 Cache Statistics:")
    PrintStyle.standard("\nResponse Cache:")
    stats = response_cache.cache.get_stats()
    for key, value in stats.items():
        PrintStyle.standard(f"  {key}: {value}")
    
    PrintStyle.standard("\nTool Cache:")
    stats = tool_cache.cache.get_stats()
    for key, value in stats.items():
        PrintStyle.standard(f"  {key}: {value}")

