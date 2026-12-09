"""Live traffic and the virtual waiting room, both kept in Redis so every container shares them.

On result day thousands of students arrive in the same minute. Instead of letting the servers fall over,
the portal admits up to CAPACITY active sessions and holds the rest in a fair, first-come queue that
admits people automatically as slots free up. Everything here fails open: if Redis is down,
everyone is let in and the stats simply show as unavailable.
"""
import os
import time

import redis

from . import cache

SESSION_TTL = 30      # a session that has missed 3 heartbeats (sent every 10 s) is considered gone
QUEUE_TTL = 45        # a queued visitor who closed the tab drops out after this long
LAT_SAMPLES = 300

K_LIVE = "live:sessions"      # zset sid -> last seen (everyone on the site)
K_ADMITTED = "wr:admitted"    # zset sid -> last seen (holding a slot)
K_QUEUE = "wr:queue"          # zset sid -> joined at (waiting in line)
K_QSEEN = "wr:qseen"          # zset sid -> last seen (to drop people who left the queue)
K_LOOKUPS = "live:lookups"
K_HITS = "live:cache_hits"
K_LAT = "live:lat_ms"
K_ADMITTED_TOTAL = "wr:admitted_total"


def _r():
    return cache.client()


def node():
    return os.getenv("APP_COLOR", "local")


# ---------- presence ----------
def heartbeat(sid):
    now = time.time()
    try:
        p = _r().pipeline()
        p.zadd(K_LIVE, {sid: now})
        p.zremrangebyscore(K_LIVE, 0, now - SESSION_TTL)
        p.execute()
    except redis.RedisError:
        pass


def record_lookup(source, seconds):
    try:
        p = _r().pipeline()
        p.incr(K_LOOKUPS)
        if source == "cache":
            p.incr(K_HITS)
        p.lpush(K_LAT, round(seconds * 1000, 2))
        p.ltrim(K_LAT, 0, LAT_SAMPLES - 1)
        p.execute()
    except redis.RedisError:
        pass


def snapshot():
    """Numbers for the live status strip. Returns None if Redis is unreachable."""
    now = time.time()
    try:
        p = _r().pipeline()
        p.zcount(K_LIVE, now - SESSION_TTL, "+inf")
        p.get(K_LOOKUPS)
        p.get(K_HITS)
        p.lrange(K_LAT, 0, LAT_SAMPLES - 1)
        p.zcard(K_QUEUE)
        online, lookups, hits, lat, queued = p.execute()
    except redis.RedisError:
        return None
    lookups, hits = int(lookups or 0), int(hits or 0)
    lat = sorted(float(x) for x in lat)
    p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))] if lat else None
    return {
        "online": int(online), "lookups": lookups, "queued": int(queued),
        "hit_rate": round(100 * hits / lookups, 1) if lookups else None,
        "p95_ms": p95, "node": node(),
    }


# ---------- waiting room ----------
def admit(sid, capacity):
    """Return (admitted, position_in_queue, queue_length)."""
    now = time.time()
    try:
        r = _r()
        r.zremrangebyscore(K_ADMITTED, 0, now - SESSION_TTL)
        stale = r.zrangebyscore(K_QSEEN, 0, now - QUEUE_TTL)
        if stale:
            r.zrem(K_QUEUE, *stale)
            r.zrem(K_QSEEN, *stale)

        if r.zscore(K_ADMITTED, sid) is not None:        # already holds a slot: keep it alive
            r.zadd(K_ADMITTED, {sid: now})
            return True, 0, r.zcard(K_QUEUE)

        r.zadd(K_QUEUE, {sid: now}, nx=True)               # join the back of the line (once)
        r.zadd(K_QSEEN, {sid: now})
        position = r.zrank(K_QUEUE, sid) + 1
        free = capacity - r.zcard(K_ADMITTED)
        if position <= free:                                # our turn
            p = r.pipeline()
            p.zadd(K_ADMITTED, {sid: now})
            p.zrem(K_QUEUE, sid)
            p.zrem(K_QSEEN, sid)
            p.incr(K_ADMITTED_TOTAL)
            p.execute()
            return True, 0, r.zcard(K_QUEUE)
        return False, position, r.zcard(K_QUEUE)
    except redis.RedisError:
        return True, 0, 0                                   # fail open


def room_stats():
    now = time.time()
    try:
        r = _r()
        return {
            "active": r.zcount(K_ADMITTED, now - SESSION_TTL, "+inf"),
            "queued": r.zcard(K_QUEUE),
            "admitted_total": int(r.get(K_ADMITTED_TOTAL) or 0),
        }
    except redis.RedisError:
        return None


def reset_room():
    try:
        _r().delete(K_ADMITTED, K_QUEUE, K_QSEEN)
    except redis.RedisError:
        pass


def reset_stats():
    try:
        _r().delete(K_LOOKUPS, K_HITS, K_LAT, K_ADMITTED_TOTAL)
    except redis.RedisError:
        pass
