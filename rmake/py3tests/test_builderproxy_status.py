"""A second status for a settled command is ignored, not a KeyError.

After the dispatcher reports a lost node's command as errored, the node's own
late status for the same command can still arrive.
"""
from rmake.multinode import messages
from rmake.multinode.server import builderproxy


class _Server(object):
    def __init__(self):
        self.errored = []

    def commandErrored(self, info, reason):
        self.errored.append((info, reason))

    def commandCompleted(self, info):
        raise AssertionError('not expected')


def _status(commandId, status):
    m = messages.CommandStatus()
    m.set(commandId, status, 'lost')
    return m


def test_second_status_for_settled_command_is_ignored():
    client = builderproxy.BuilderNodeClient.__new__(
        builderproxy.BuilderNodeClient)
    client.node = None
    client.server = _Server()
    client._commands = {'c1': 'info'}
    client.messageReceived(_status('c1', messages.CommandStatus.ERROR))
    assert client.server.errored == [('info', 'lost')]
    assert 'c1' not in client._commands
    client.messageReceived(_status('c1', messages.CommandStatus.ERROR))
    assert client.server.errored == [('info', 'lost')]
