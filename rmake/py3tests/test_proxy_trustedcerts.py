"""The internal proxy verifies https upstreams against the CAs the operator
names in trustedCerts; the default is the system store, and there is no way
to turn verification off."""
from rmake.server import repos
from rmake.server import servercfg


def _cfg(tmp_path):
    cfg = servercfg.rMakeConfiguration(False)
    cfg.serverDir = str(tmp_path)
    return cfg


def test_default_is_empty(tmp_path):
    cfg = _cfg(tmp_path)
    assert list(cfg.trustedCerts) == []
    assert list(repos.makeProxyConfig(cfg).trustedCerts) == []


def test_proxy_config_carries_the_ca(tmp_path):
    cfg = _cfg(tmp_path)
    cfg.trustedCerts = ['/etc/ca-one.crt', '/etc/ca-two.crt']
    assert list(repos.makeProxyConfig(cfg).trustedCerts) == [
        '/etc/ca-one.crt', '/etc/ca-two.crt']


def test_stored_proxy_serverrc_names_the_ca(tmp_path):
    cfg = _cfg(tmp_path)
    cfg.trustedCerts = ['/etc/ca-one.crt']
    out = tmp_path / 'serverrc'
    with open(out, 'w') as f:
        repos.makeProxyConfig(cfg).store(f, includeDocs=False)
    lines = [x.split() for x in out.read_text().splitlines()]
    assert ['trustedCerts', '/etc/ca-one.crt'] in lines


def test_server_option_is_read_from_a_config_file(tmp_path):
    rc = tmp_path / 'serverrc'
    rc.write_text('trustedCerts /etc/ca-one.crt\n')
    cfg = servercfg.rMakeConfiguration(False)
    cfg.read(str(rc))
    assert list(cfg.trustedCerts) == ['/etc/ca-one.crt']
