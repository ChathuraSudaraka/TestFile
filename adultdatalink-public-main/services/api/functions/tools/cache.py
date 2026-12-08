import time
import hashlib
import json

def generate_cache_key(params: dict) -> str:
    """Generate a unique cache key based on route parameters."""
    params_str = json.dumps(params, sort_keys=True)
    return hashlib.md5(params_str.encode()).hexdigest()

def get_cache(cache_dict, key):
    return cache_dict.get(key, None)

def set_cache(cache_dict, key: str, data: dict):
    cache_dict[key] = data
