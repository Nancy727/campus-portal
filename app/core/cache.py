"""Redis cache. If Redis is down the app keeps working and simply reads from Postgres."""
import json
import os

import redis

ENABLED = os.getenv("CACHE_ENABLED", "true").lower() == "true"
_client = None


def client():
    global _client
    if _client is None:
        _client = redis.Redis.from_url(
            os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            socket_timeout=0.5, socket_connect_timeout=0.5, decode_responses=True,
        )
    return _client


def get_json(key):
    if not ENABLED:
        return None
    try:
        raw = client().get(key)
        return json.loads(raw) if raw is not None else None
    except redis.RedisError:
        return None


def set_json(key, value, ttl=3600):
    if not ENABLED:
        return
    try:
        client().set(key, json.dumps(value), ex=ttl)
    except redis.RedisError:
        pass


def flush(prefix):
    """Delete every key starting with prefix. Returns how many were removed."""
    try:
        keys = list(client().scan_iter(f"{prefix}*", count=500))
        if keys:
            client().delete(*keys)
        return len(keys)
    except redis.RedisError:
        return 0


def ping():
    try:
        return bool(client().ping())
    except redis.RedisError:
        return False
