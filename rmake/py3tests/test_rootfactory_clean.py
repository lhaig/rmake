"""Cleaning a chroot whose root directory is not writable (the RPM filesystem
package makes it 0555): the owner's directories are made writable and the
removal retried."""
import logging
import os

from rmake.worker.chroot import rootfactory


def _factory():
    f = rootfactory.rMakeChroot.__new__(rootfactory.rMakeChroot)
    f.logger = logging.getLogger('test')
    f.chrootCache = None
    f.lockFile = None
    f.canChroot = lambda: False
    return f


def _makeRoot(tmp_path):
    root = tmp_path / 'root'
    (root / 'tmp').mkdir(parents=True)
    (root / 'tmp').chmod(0o1777)
    (root / 'tmp' / 'f').write_text('x')
    (root / 'usr' / 'share').mkdir(parents=True)
    (root / 'usr' / 'share' / 'g').write_text('y')
    (root / 'usr').chmod(0o555)
    root.chmod(0o555)
    return root


def test_clean_removes_a_read_only_root(tmp_path):
    root = _makeRoot(tmp_path)
    try:
        assert _factory().clean(str(root)) is True
        assert not os.path.exists(root)
    finally:
        # never leave an undeletable tree behind for pytest's tmp_path cleanup
        if root.exists():
            rootfactory.rMakeChroot._makeWritable(str(root))


def test_make_writable_adds_owner_rwx_to_directories(tmp_path):
    root = _makeRoot(tmp_path)
    rootfactory.rMakeChroot._makeWritable(str(root))
    assert (root.stat().st_mode & 0o700) == 0o700
    assert ((root / 'usr').stat().st_mode & 0o700) == 0o700
    assert ((root / 'usr' / 'share').stat().st_mode & 0o700) == 0o700


def test_clean_removes_tmp_below_a_read_only_root(tmp_path):
    root = _makeRoot(tmp_path)
    try:
        assert _factory()._removeTree(str(root / 'tmp')) is True
        assert not (root / 'tmp').exists()
    finally:
        rootfactory.rMakeChroot._makeWritable(str(root))
