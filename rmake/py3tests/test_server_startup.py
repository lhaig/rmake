"""Server start-up pieces that Python 3 broke or that assumed a proxy."""
from rmake.server import daemon
from rmake.server import servercfg


def test_slot_count_without_nodes(jobDb):
    db = jobDb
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
    bus = messagebus.MessageBus('127.0.0.1', 0, str(tmp_path / 'bus.log'))
    try:
        start = time.time()
        bus.handleRequestIfReady()
        assert time.time() - start < 5
    finally:
        bus._close()


def test_messagebus_binds_the_given_host_only(tmp_path):
    """The bus the server starts listens on loopback, not on every
    interface, and an IPv4 address gets an IPv4 socket."""
    import socket
    from rmake.multinode.server import messagebus
    bus = messagebus.MessageBus('127.0.0.1', 0, str(tmp_path / 'bus.log'))
    try:
        sock = bus._server.socket
        assert sock.family == socket.AF_INET
        assert sock.getsockname()[0] == '127.0.0.1'
    finally:
        bus._close()


def test_messagebus_ipv6_host_gets_an_ipv6_socket(tmp_path):
    import socket
    from rmake.multinode.server import messagebus
    try:
        bus = messagebus.MessageBus('::1', 0, str(tmp_path / 'bus.log'))
    except OSError:
        import pytest
        pytest.skip('no IPv6 loopback')
    try:
        assert bus._server.socket.family == socket.AF_INET6
    finally:
        bus._close()


def test_daemon_binds_the_bus_to_loopback():
    assert servercfg.MESSAGE_BUS_BIND == '127.0.0.1'
