"""The internal proxy is only allowed to contact the rMake repository and
the hosts the operator lists."""
from rmake.server import servercfg


def _cfg(reposUrl, extra=()):
    cfg = servercfg.rMakeConfiguration(False)
    cfg.reposUrl = reposUrl
    cfg.proxyAllowedUpstreams = list(extra)
    return cfg


def test_external_repository_is_allowed():
    cfg = _cfg('http://repo.example.com:8080')
    assert cfg.getProxyUpstreams() == ['repo.example.com:8080']


def test_local_repository_adds_only_the_translated_host():
    cfg = _cfg('http://LOCAL:7777')
    cfg.hostName = 'build.example.com'
    assert cfg.getProxyUpstreams() == ['build.example.com:7777']


def test_operator_entries_are_appended_once():
    cfg = _cfg('https://repo.example.com',
               ['*.example.org', 'repo.example.com'])
    assert cfg.getProxyUpstreams() == ['repo.example.com', '*.example.org']


def test_default_allows_no_other_host():
    assert _cfg('http://LOCAL:7777').proxyAllowedUpstreams == []
