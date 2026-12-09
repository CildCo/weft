import copy
import json
import logging
import threading
import time
from collections import OrderedDict

from odf.settings import get_settings

log = logging.getLogger(__name__)
PREFIX = "odf:cache:"


class _LocalBackend:
    name = "local"

    def __init__(self):
        self._lock = threading.Lock()
        self._cache: OrderedDict[str, tuple[float, dict]] = OrderedDict()

    def get(self, key):
        now = time.time()
        with self._lock:
            item = self._cache.get(key)
            if not item:
                return None
            expires, value = item
            if expires <= now:
                self._cache.pop(key, None)
                return None
            self._cache.move_to_end(key)
            return copy.deepcopy(value)

    def put(self, key, value, ttl_s, max_size=128):
        with self._lock:
            self._cache[key] = (time.time() + ttl_s, copy.deepcopy(value))
            self._cache.move_to_end(key)
            while len(self._cache) > max(1, max_size):
                self._cache.popitem(last=False)

    def clear(self):
        with self._lock:
            self._cache.clear()


class _RedisBackend:
    name = "redis"

    def __init__(self, url):
        import redis

        self.client = redis.Redis.from_url(url, decode_responses=True)
        self.client.ping()

    def get(self, key):
        try:
            raw = self.client.get(PREFIX + key)
        except Exception as error:
            log.warning("redis cache read failed: %s", error)
            return None
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    def put(self, key, value, ttl_s, max_size=128):
        try:
            self.client.setex(PREFIX + key, max(1, int(ttl_s)),
                              json.dumps(value, default=str))
        except Exception as error:
            log.warning("redis cache write failed: %s", error)

    def clear(self):
        try:
            for key in self.client.scan_iter(PREFIX + "*"):
                self.client.delete(key)
        except Exception as error:
            log.warning("redis cache clear failed: %s", error)


_backend = None
_backend_lock = threading.Lock()


def _make_backend():
    url = (get_settings().redis_url or "").strip()
    if not url:
        return _LocalBackend()
    try:
        backend = _RedisBackend(url)
        log.info("shared cache enabled: redis")
        return backend
    except Exception as error:
        log.warning("redis unavailable (%s); using process cache", error)
        return _LocalBackend()


def backend():
    global _backend
    if _backend is None:
        with _backend_lock:
            if _backend is None:
                _backend = _make_backend()
    return _backend


def set_backend(instance):
    global _backend
    _backend = instance


def reset_backend():
    global _backend
    _backend = None


def backend_name():
    return backend().name


def clear() -> None:
    backend().clear()


def get(key: str, kind: str = "cache"):
    value = backend().get("%s:%s" % (kind, key))
    _hit(kind, value is not None)
    return value


def _hit(kind: str, hit: bool) -> None:
    try:
        from odf.api.metrics import inc
        inc("query_cache_hits" if hit else "query_cache_misses", kind=kind)
    except Exception:
        pass


def put(key: str, value: dict, ttl_s: int, max_size: int = 128,
        kind: str = "cache") -> None:
    if ttl_s <= 0:
        return
    backend().put("%s:%s" % (kind, key), value, ttl_s, max_size)
