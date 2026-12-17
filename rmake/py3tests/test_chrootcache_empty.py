"""An empty (not yet created) chroot cache directory has no partial match."""
from rmake.lib import chrootcache


def test_find_partial_match_without_cache_dir(tmp_path):
    cache = chrootcache.LocalChrootCache(str(tmp_path / 'chrootcache'))
    assert cache.findPartialMatch(object()) is None
