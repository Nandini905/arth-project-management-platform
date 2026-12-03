from types import SimpleNamespace

from app.core import cache


def test_invalid_cache_configuration_falls_back(monkeypatch):
    cache.redis_client.cache_clear()
    monkeypatch.setattr(cache, "get_settings", lambda: SimpleNamespace(redis_url="invalid-cache-url"))
    try:
        assert cache.read("test") is None
        cache.write("test", {"total": 1})
    finally:
        cache.redis_client.cache_clear()
