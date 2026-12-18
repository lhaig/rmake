"""The internal proxy's upstream allow-list is the repository rMake uses plus
the operator's entries; it is never a wildcard."""
from rmake.server import repos
from rmake.server import servercfg


def _cfg(tmp_path, reposUrl=None, extra=None):
    cfg = servercfg.rMakeConfiguration(False)
    cfg.serverDir = str(tmp_path)
    if reposUrl is not None:
        cfg.reposUrl = reposUrl
    if extra is not None:
        cfg.proxyAllowedUpstreams = extra
    return cfg


def test_external_repository_and_operator_entry(tmp_path):
    cfg = _cfg(tmp_path, 'https://repo.example.com:8443/conary/',
               ['mirror.example.org'])
    allowed = list(repos.makeProxyConfig(cfg).proxyAllowedUpstreams)
    assert allowed == list(cfg.getProxyUpstreams())
    assert allowed == ['repo.example.com:8443', 'mirror.example.org']
    assert '*' not in allowed


def test_default_config(tmp_path):
    cfg = _cfg(tmp_path)
    allowed = list(repos.makeProxyConfig(cfg).proxyAllowedUpstreams)
    assert allowed == list(cfg.getProxyUpstreams())
    assert allowed
    assert '*' not in allowed


def test_stored_proxy_serverrc_has_no_wildcard(tmp_path):
    cfg = _cfg(tmp_path, 'https://repo.example.com:8443/conary/',
               ['mirror.example.org'])
    out = tmp_path / 'serverrc'
    with open(out, 'w') as f:
        repos.makeProxyConfig(cfg).store(f, includeDocs=False)
    lines = [x.split() for x in out.read_text().splitlines()]
    assert ['proxyAllowedUpstreams', 'repo.example.com:8443'] in lines
    assert ['proxyAllowedUpstreams', 'mirror.example.org'] in lines
    assert ['proxyAllowedUpstreams', '*'] not in lines
