"""The message bus has no auth or TLS, so every call site must bind loopback."""
from rmake.multinode.server import messagebus
from rmake.server import daemon
from rmake.server import servercfg


class FakeBus:
    """Stands in for MessageBus: records its arguments, binds nothing."""
    built = []

    def __init__(self, host, port, logPath, messagePath=None):
        self.host = host
        self.closed = False
        FakeBus.built.append(self)

    def _close(self):
        self.closed = True


def _installFake(monkeypatch):
    FakeBus.built = []
    monkeypatch.setattr(messagebus, 'MessageBus', FakeBus)
    return FakeBus.built


def test_daemon_passes_loopback_to_messagebus(tmp_path, monkeypatch):
    built = _installFake(monkeypatch)
    cfg = servercfg.rMakeConfiguration(False)
    cfg.logDir = str(tmp_path)
    cfg.messageBusHost = None
    proc = daemon.RmakeServerProc.__new__(daemon.RmakeServerProc)
    proc.cfg = cfg
    # a truthy pid takes the parent branch; the real _fork would fork
    proc._fork = lambda *a, **kw: 12345

    proc._startMessageBus()

    assert len(built) == 1
    assert built[0].host == servercfg.MESSAGE_BUS_BIND
    assert built[0].host == '127.0.0.1'
    assert built[0].closed


def test_standalone_bind_default_is_loopback(tmp_path, monkeypatch):
    built = _installFake(monkeypatch)
    monkeypatch.setattr(messagebus, 'daemonize', lambda: False)

    rc = messagebus.main(['-l', str(tmp_path / 'bus.log')])

    assert rc == 0
    assert [b.host for b in built] == ['127.0.0.1']


def test_standalone_bind_option_is_honoured(tmp_path, monkeypatch):
    built = _installFake(monkeypatch)
    monkeypatch.setattr(messagebus, 'daemonize', lambda: False)

    messagebus.main(['-b', '10.0.0.1', '-l', str(tmp_path / 'bus.log')])

    assert [b.host for b in built] == ['10.0.0.1']
