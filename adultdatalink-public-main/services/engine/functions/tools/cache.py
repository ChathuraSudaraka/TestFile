import time
import hashlib
import json

def generate_cache_key(params: dict) -> str:
    """Generate a unique cache key based on route parameters."""
    params_str = json.dumps(params, sort_keys=True)
    return hashlib.md5(params_str.encode()).hexdigest()

def get_cache(cache_dict, cache_ttl, key):
    """Fetches data from cache if it's not expired and resets the timer."""
    if key in cache_dict:
        cached_data = cache_dict[key]
        if time.time() - cached_data['timestamp'] < cache_ttl:
            cached_data['timestamp'] = time.time()
            return cached_data['data']
        else:
            del cache_dict[key]  # Remove expired cache
    return None

def set_cache(cache_dict, key, data):
    """Stores data in cache with current timestamp."""
    cache_dict[key] = {
        'data': data,
        'timestamp': time.time()
    }
