from odf.modelstudio import cache


class FakeBackend:
    name = "fake"

    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def put(self, key, value, ttl_s, max_size=128):
        self.data[key] = value

    def clear(self):
        self.data.clear()


def test_cache_uses_kind_namespace():
    backend = FakeBackend()
    cache.set_backend(backend)
    try:
        cache.put("key", {"value": 1}, 60, kind="dashboard")
        assert cache.get("key", "dashboard") == {"value": 1}
        assert cache.get("key", "metric") is None
    finally:
        cache.reset_backend()


def test_cache_clear_removes_all_kinds():
    backend = FakeBackend()
    cache.set_backend(backend)
    try:
        cache.put("a", {"value": 1}, 60, kind="preview")
        cache.put("b", {"value": 2}, 60, kind="metric")
        cache.clear()
        assert cache.get("a", "preview") is None
        assert cache.get("b", "metric") is None
    finally:
        cache.reset_backend()


def test_zero_ttl_is_not_stored():
    backend = FakeBackend()
    cache.set_backend(backend)
    try:
        cache.put("a", {"value": 1}, 0)
        assert cache.get("a") is None
    finally:
        cache.reset_backend()


def test_local_backend_expires_values(monkeypatch):
    now = {"value": 1000.0}
    monkeypatch.setattr(cache.time, "time", lambda: now["value"])
    backend = cache._LocalBackend()
    cache.set_backend(backend)
    try:
        cache.put("k", {"value": 1}, 5)
        assert cache.get("k") == {"value": 1}
        now["value"] += 6
        assert cache.get("k") is None
    finally:
        cache.reset_backend()
