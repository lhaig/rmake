"""Job configurations that cross the message bus carry no repository
credentials; the build node supplies its own (reposUser in noderc).

Table-driven over the four command types that carry a configuration."""
import pytest

from conary import versions
from conary.deps import deps

from rmake.build import buildcfg
from rmake.build import buildjob
from rmake.build import buildtrove
from rmake.build import dephandler
from rmake.multinode import messages
from rmake.multinode import workernode
from rmake.node import nodecfg

SECRET = 'hunter2-not-a-real-password'
NODE_SECRET = 'node-side-not-a-real-password'


def _cfg():
    cfg = buildcfg.BuildConfiguration(False, ignoreErrors=True)
    cfg.user.addServerGlob('localhost', 'admin', SECRET)
    cfg.entitlement.addEntitlement('localhost', 'ENTITLEMENT-' + SECRET)
    cfg.rmakeUser = ('rmake', SECRET)
    cfg.repositoryMap['localhost'] = 'https://example.invalid/conary/'
    return cfg


def _trove():
    return buildtrove.BuildTrove(
        1, 'hello:source',
        versions.ThawVersion('/localhost@rmake:e2e/1234567890.000:1.0-1'),
        deps.parseFlavor('is: x86'))


def _job():
    job = buildjob.BuildJob(1, uuid='uuid-1', owner='me')
    job.addBuildTrove(_trove())
    job.setMainConfig(_cfg())
    return job


def _build():
    return messages.BuildCommand('c1', _cfg(), 1, _trove(), [], [],
                                 versions.Label('localhost@rmake:e2e'))


def _action():
    return messages.ActionCommand('c1', 'stop', _cfg(), 1, _trove(), None)


def _load():
    return messages.LoadCommand('c1', _job(), [], 'rmake-e2e')


def _resolve():
    return messages.ResolveCommand(
        'c1', 1, dephandler.ResolveJob(_trove(), _cfg()), None)


COMMANDS = [_build, _action, _load, _resolve]


def _envelope(m):
    headers, stream, size = m.freeze()
    stream.seek(0)
    return repr(headers).encode() + stream.read(size)


def _wire(m):
    """The message as the receiving node builds it from the bytes."""
    new = type(m)()
    new.headers = m.headers
    new.loadPayloadFromString(m.payloadToString())
    return new


@pytest.mark.parametrize('make', COMMANDS)
def test_no_credentials_in_envelope(make):
    raw = _envelope(make())
    assert SECRET.encode() not in raw
    assert b'ENTITLEMENT' not in raw
    # the rest of the configuration does travel
    assert b'example.invalid' in raw


@pytest.mark.parametrize('make', COMMANDS)
def test_sender_config_is_left_alone(make):
    m = make()
    m.payloadToString()
    if isinstance(m, (messages.BuildCommand, messages.ActionCommand)):
        cfg = m.getBuildConfig()
    elif isinstance(m, messages.LoadCommand):
        cfg = m.getJob().getMainConfig()
    else:
        cfg = m.getResolveJob().getConfig()
    assert list(cfg.user)


class _Node(workernode.rMakeWorkerNodeServer):
    """The node server without a worker, a bus client or a log."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.client = None
        self.seen = []

    def buildTrove(self, buildCfg, *args, **kw):
        self.seen.append(buildCfg)

    def actOnTrove(self, name, buildCfg, *args, **kw):
        self.seen.append(buildCfg)

    def resolve(self, resolveJob, *args, **kw):
        self.seen.append(resolveJob.getConfig())

    def loadTroves(self, job, *args, **kw):
        self.seen.extend(job.iterConfigList())


def _noderc():
    cfg = nodecfg.NodeConfiguration(False)
    cfg.reposUser.addServerGlob('rmake-e2e', 'rmake', NODE_SECRET)
    cfg.reposUser.addServerGlob('localhost', 'admin', NODE_SECRET)
    return cfg


HANDLERS = {
    messages.BuildCommand: 'receivedBuildCommand',
    messages.ActionCommand: 'receivedActionCommand',
    messages.LoadCommand: 'receivedLoadCommand',
    messages.ResolveCommand: 'receivedResolveCommand',
}


@pytest.mark.parametrize('make', COMMANDS)
def test_node_adds_its_own_credentials(make, monkeypatch):
    node = _Node(_noderc())
    monkeypatch.setattr(workernode, 'DirectRmakeBusPublisher',
                        lambda *a, **kw: None)
    monkeypatch.setattr(workernode, 'RmakeBusPublisher',
                        lambda *a, **kw: type('P', (), {'attach': lambda s, t: None})())
    m = _wire(make())
    # nothing from the sender
    getattr(node, HANDLERS[type(m)])(m)
    assert node.seen
    for cfg in node.seen:
        users = dict((x[0], x[2]) for x in cfg.user)
        assert users.get('localhost') == NODE_SECRET
        assert users.get('rmake-e2e') == NODE_SECRET
        assert SECRET not in repr(list(cfg.user))
