"""The database authentication cache stores and finds a session."""
from rmake.db import authcache
from rmake.db import database


def test_cache_then_check(tmp_path):
    db = database.Database(('sqlite', str(tmp_path / 'rmake.db')),
                           str(tmp_path / 'contents'))
    db.loadSchema()
    cache = authcache.AuthenticationCache(db)
    items = ['user', 'secret', '127.0.0.1']
    assert cache.checkCache(items) is False
    cache.cache(items)
    assert cache.checkCache(items) is True
    assert cache.checkCache(['user', 'other', '127.0.0.1']) is False
