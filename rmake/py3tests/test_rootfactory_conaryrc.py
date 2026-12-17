"""createConaryRc writes the file and closes it, and logs failures."""
import io

from rmake.worker.chroot import rootfactory


class _Cfg(object):
    root = None

    def storeConaryCfg(self, out):
        out.write('root %s\n' % self.root)


class _Logger(object):
    def __init__(self):
        self.errors = []

    def error(self, msg, *args):
        self.errors.append(msg % args)


def _factory(root, canChroot):
    f = rootfactory.rMakeChroot.__new__(rootfactory.rMakeChroot)
    f.cfg = _Cfg()
    f.cfg.root = str(root)
    f.logger = _Logger()
    f.canChroot = lambda: canChroot
    return f


def test_writes_prechroot_conaryrc(tmp_path):
    (tmp_path / 'etc').mkdir()
    f = _factory(tmp_path, True)
    f.createConaryRc()
    assert (tmp_path / 'etc/conaryrc.prechroot').read_text() == 'root /\n'
    assert f.cfg.root == str(tmp_path)
    assert not f.logger.errors


def test_writes_rmake_conaryrc(tmp_path):
    (tmp_path / 'etc').mkdir()
    f = _factory(tmp_path, False)
    f.createConaryRc()
    text = (tmp_path / 'etc/conaryrc.rmake').read_text()
    assert text == 'root %s\n' % tmp_path


def test_failed_open_is_logged_not_masked(tmp_path):
    f = _factory(tmp_path, False)   # no etc directory
    f.createConaryRc()
    assert len(f.logger.errors) == 1
    assert 'Error writing conaryrc' in f.logger.errors[0]


def test_can_chroot_false_without_rmake_user(monkeypatch):
    def missing(name):
        raise KeyError(name)
    monkeypatch.setattr(rootfactory.pwd, 'getpwnam', missing)
    f = rootfactory.rMakeChroot.__new__(rootfactory.rMakeChroot)
    assert f.canChroot() is False
