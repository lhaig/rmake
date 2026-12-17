"""A build node that disappears fails its commands, naming the node, and the
dispatcher keeps serving."""
import logging
import types

from conary import versions
from conary.deps import deps

from rmake.build import buildcfg
from rmake.build import buildtrove
from rmake.multinode import messages
from rmake.multinode import nodetypes
from rmake.multinode.server import dispatcher


class _Db(object):
    def __init__(self):
        self.removed = []

    def addNode(self, *args):
        pass

    def removeNode(self, name):
        self.removed.append(name)

    def commit(self):
        pass


class _Bus(object):
    def __init__(self):
        self.sent = []
        self.logger = logging.getLogger('test-dispatcher')

    def sendMessage(self, destination, m):
        self.sent.append((destination, m))


class _Client(object):
    def __init__(self):
        self.bus = _Bus()

    def getBusClient(self):
        return self.bus

    commandLost = dispatcher.DispatcherNodeClient.commandLost

    def assignCommand(self, command, node):
        command.setTargetNode(node.sessionId)


def _node(name='e2e-node'):
    return types.SimpleNamespace(
        name=name, host='h', slots=1, buildFlavors=[], chroots=[],
        chrootLimit=2, nodeInfo=types.SimpleNamespace(
            loadavg=[0], getLoadAverage=lambda n: 0),
        loadThreshold=10, sessionId=None)


def _server():
    srv = dispatcher.DispatcherServer.__new__(dispatcher.DispatcherServer)
    srv.db = _Db()
    srv.client = _Client()
    srv._logger = logging.getLogger('test-dispatcher')
    srv._nodes = dispatcher.NodeList(srv.db, srv._logger)
    srv._queuedCommands = []
    srv._queuedCommandsById = {}
    return srv


def _command():
    trv = buildtrove.BuildTrove(
        1, 'hello:source',
        versions.ThawVersion('/localhost@rmake:e2e/1234567890.000:1.0-1'),
        deps.parseFlavor('is: x86'))
    cfg = buildcfg.BuildConfiguration(False, ignoreErrors=True)
    return messages.BuildCommand('cmd-1', cfg, 1, trv, [], [],
                                 versions.Label('localhost@rmake:e2e'))


def test_node_loss_errors_its_commands_naming_the_node():
    srv = _server()
    srv.nodeRegistered('sess-1', _node())
    cmd = _command()
    srv.requestCommandAssignment(cmd)
    assert srv.listAssignedCommands() == [('cmd-1', 'sess-1')]

    srv.nodeDisconnected('sess-1')

    statuses = [m for dest, m in srv.client.bus.sent
                if dest == '/commandstatus']
    assert len(statuses) == 1
    st = statuses[0]
    assert st.isErrored() and st.getCommandId() == 'cmd-1'
    text = str(st.getFailureReason())
    assert 'e2e-node' in text and 'hello' in text
    # the node table is clean and the database forgot the node
    assert srv.listNodes() == []
    assert srv.listAssignedCommands() == []
    assert srv.db.removed == ['e2e-node']


def test_unknown_session_does_not_crash():
    srv = _server()
    srv.nodeDisconnected('nobody')
    assert srv.client.bus.sent == []


def test_remove_of_unknown_session_does_not_crash():
    nodes = dispatcher.NodeList(_Db())
    assert nodes.remove('nobody') == (None, [])


def test_idle_node_loss_sends_nothing():
    srv = _server()
    srv.nodeRegistered('sess-1', _node())
    srv.nodeDisconnected('sess-1')
    assert srv.client.bus.sent == []
    assert srv.listNodes() == []
