"""Server start-up pieces that Python 3 broke or that assumed a proxy."""
from rmake.db import database
from rmake.server import daemon
from rmake.server import servercfg


def test_slot_count_without_nodes(tmp_path):
    db = database.Database(('sqlite', str(tmp_path / 'rmake.db')),
                           str(tmp_path / 'contents'))
    db.loadSchema()
    assert db.nodeStore.getSlotCount() == 1
    assert db.getEmptySlots() == 1


def _proc(proxyUrl):
    cfg = servercfg.rMakeConfiguration(False)
    cfg.proxyUrl = proxyUrl
    proc = daemon.RmakeServerProc.__new__(daemon.RmakeServerProc)
    proc.cfg = cfg

    def noFork(*args, **kw):
        raise AssertionError('proxy must not be forked')
    proc._fork = noFork
    return proc


def test_no_proxy_is_not_started():
    assert _proc(None)._startProxy() is None


def test_external_proxy_is_not_started():
    assert _proc('http://proxy.example.com:7778')._startProxy() is None


def test_is_external_proxy_is_a_bool():
    cfg = servercfg.rMakeConfiguration(False)
    cfg.proxyUrl = None
    assert cfg.isExternalProxy() is False


def test_messagebus_idle_wait_is_bounded(tmp_path):
    """A signal does not interrupt poll() on Python 3, so the idle wait has
    to be short or SIGTERM would go unnoticed until a message arrived."""
    import time
    from rmake.multinode.server import messagebus
    bus = messagebus.MessageBus('', 0, str(tmp_path / 'bus.log'))
    try:
        start = time.time()
        bus.handleRequestIfReady()
        assert time.time() - start < 5
    finally:
        bus._close()
