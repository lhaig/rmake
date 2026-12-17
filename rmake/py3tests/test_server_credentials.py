"""The RPC server never hands the upstream repository password to a client:
getRepositoryInfo returns only the account of the internal repository."""
from rmake.server import server
from rmake.server import servercfg

SECRET = 'hunter2-not-a-real-password'


def _server(internal=True):
    cfg = servercfg.rMakeConfiguration(False)
    cfg.reposName = 'rmake-e2e'
    if internal:
        cfg.reposUser.addServerGlob('rmake-e2e', 'rmake', 'internal-pw')
    cfg.reposUser.addServerGlob('localhost', 'admin', SECRET)
    cfg.reposUser.addServerGlob('*.example.com', 'ci', SECRET)
    srv = server.rMakeServer.__new__(server.rMakeServer)
    srv.cfg = cfg
    return srv


def test_repository_info_has_only_the_internal_account():
    name, repoMap, users, proxy = _server().getRepositoryInfo(None)
    assert name == 'rmake-e2e'
    assert [tuple(x) for x in users] == [('rmake-e2e', 'rmake', 'internal-pw')]
    assert SECRET not in repr((name, repoMap, users, proxy))


def test_repository_info_without_internal_account():
    users = _server(internal=False).getRepositoryInfo(None)[2]
    assert users == []


def test_message_bus_info_is_loopback_for_a_local_bus():
    srv = _server()
    srv.cfg.messageBusHost = None
    info = srv.getMessageBusInfo(None)
    assert info['host'] == '127.0.0.1'


def test_message_bus_info_keeps_a_remote_host():
    srv = _server()
    srv.cfg.messageBusHost = 'bus.example.com'
    assert srv.getMessageBusInfo(None)['host'] == 'bus.example.com'
