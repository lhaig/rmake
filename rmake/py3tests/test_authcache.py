"""The database authentication cache stores and finds a session."""
from rmake.db import authcache


def test_cache_then_check(jobDb):
    cache = authcache.AuthenticationCache(jobDb)
    items = ['user', 'secret', '127.0.0.1']
    assert cache.checkCache(items) is False
    cache.cache(items)
    assert cache.checkCache(items) is True
    assert cache.checkCache(['user', 'other', '127.0.0.1']) is False
