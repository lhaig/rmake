"""rmake ping: the command exists, and rMakeClient.ping re-raises the real error."""
import pytest

from rmake import errors
from rmake.cmdline import command
from rmake.server import client as rmclient


class _Proxy:
    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def ping(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionRefusedError('no server')
        return True


def _client(failures):
    c = rmclient.rMakeClient.__new__(rmclient.rMakeClient)
    c.proxy = _Proxy(failures)
    return c


def test_ping_retries_then_succeeds():
    assert _client(2).ping(seconds=1, sleep=0.01) is True


def test_ping_reraises_the_last_error():
    # a bare raise after the loop gave "No active exception to reraise"
    with pytest.raises(ConnectionRefusedError):
        _client(10 ** 6).ping(seconds=0.05, sleep=0.01)


def test_ping_without_an_attempt_is_an_open_error():
    with pytest.raises(errors.OpenError):
        _client(0).ping(seconds=0)


class _Helper:
    def __init__(self, client):
        self.client = client


class _Cfg:
    rmakeUrl = 'unix:///nonexistent'


def _run(client, args=('rmake', 'ping')):
    cmd = command.PingCommand()
    return cmd.runCommand(_Helper(client), _Cfg(), {'wait': '0.05'}, list(args))


def test_ping_command_is_registered():
    assert command.PingCommand in command._commands
    assert command.PingCommand.commands == ['ping']


def test_ping_command_success(capsys):
    assert _run(_client(0)) == 0
    assert 'is alive' in capsys.readouterr().out


def test_ping_command_failure(capsys):
    assert _run(_client(10 ** 6)) == 1
    assert 'did not answer' in capsys.readouterr().err
