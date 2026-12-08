"""Atomic shared token bucket, fail open on optional cache outage."""
from django.conf import settings
from redis.exceptions import RedisError

from tutberry.adapters.valkey_cache import client_for

SCRIPT = """
local t = redis.call('TIME')
local now = tonumber(t[1]) + tonumber(t[2])/1000000
local v = redis.call('HMGET', KEYS[1], 'tokens', 'time')
local tokens = math.min(20, tonumber(v[1] or 20) + math.max(0, now-tonumber(v[2] or now))/3)
local allowed = 0
if tokens >= 1 then tokens = tokens-1; allowed = 1 end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'time', now)
redis.call('EXPIRE', KEYS[1], 60)
return {allowed, math.floor(tokens), math.ceil((1-math.min(1,tokens))*3)}
"""

def allow_booking(user_id):
    client = client_for(settings.CACHE_URL)
    try:
        allowed, remaining, reset = client.eval(SCRIPT, 1, f"rate:booking:{user_id}")
        return bool(allowed), int(remaining), int(reset)
    except RedisError:
        return True, 20, 0
    finally:
        client.close()


# Search permits bursts while remaining well above the 20 requests/s NFR test.
SEARCH_LIMIT = 1800
SEARCH_SCRIPT = """
local t = redis.call('TIME')
local now = tonumber(t[1]) + tonumber(t[2])/1000000
local v = redis.call('HMGET', KEYS[1], 'tokens', 'time')
local tokens = math.min(1800, tonumber(v[1] or 1800) + math.max(0, now-tonumber(v[2] or now))*30)
local allowed = 0
if tokens >= 1 then tokens = tokens-1; allowed = 1 end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'time', now)
redis.call('EXPIRE', KEYS[1], 60)
return {allowed, math.floor(tokens), math.ceil((1-math.min(1,tokens))/30)}
"""


def allow_search(identity):
    client = client_for(settings.CACHE_URL)
    try:
        allowed, remaining, reset = client.eval(SEARCH_SCRIPT, 1, f"rate:search:{identity}")
        return bool(allowed), int(remaining), int(reset)
    except RedisError:
        return True, SEARCH_LIMIT, 0
    finally:
        client.close()


def limit_headers(limit, remaining, reset):
    return {"Retry-After": str(max(1, reset)), "RateLimit-Limit": str(limit),
            "RateLimit-Remaining": str(remaining), "RateLimit-Reset": str(max(1, reset))}
