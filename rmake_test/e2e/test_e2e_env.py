"""
Fast checks (no driver run, no CAP_SYS_ADMIN needed) that the local e2e test
always runs driver.sh in local mode, whatever hosted settings the caller
exported.
"""
import os
import subprocess

import pytest

import test_e2e

HOSTED = {'E2E_REPO': 'hosted', 'REPO_URL': 'https://x/conary/',
        'REPO_MODE': 'hosted', 'REPO_CA': '/c', 'REPO_PWFILE': '/p',
        'REPO_USER': 'admin'}


def test_local_env_overrides_exported_hosted():
    env = test_e2e._localEnv(dict(HOSTED, PATH='/bin', E2E_STATE='/s',
            REPO_PORT='1'))
    assert env['E2E_REPO'] == 'local'
    for name in test_e2e.HOSTED_ONLY:
        assert name not in env
    assert env['PATH'] == '/bin'
    assert env['E2E_STATE'] == '/s'
    assert env['REPO_PORT'] == '1'


@pytest.mark.parametrize('name', test_e2e.HOSTED_ONLY)
def test_every_hosted_only_name_is_covered(name):
    assert name in HOSTED
    assert name not in test_e2e._localEnv(HOSTED)


def test_fixture_hands_driver_the_local_env(monkeypatch):
    for k, v in HOSTED.items():
        monkeypatch.setenv(k, v)
    seen = {}

    def fakeRun(args, **kw):
        seen.update(kw)
        return subprocess.CompletedProcess(args, 0, stdout='')

    monkeypatch.setattr(test_e2e.subprocess, 'run', fakeRun)
    assert test_e2e._runDriver() == (0, '')
    env = seen.get('env')
    assert env is not None
    assert env['E2E_REPO'] == 'local'
    for name in test_e2e.HOSTED_ONLY:
        assert name not in env
    assert env['PATH'] == os.environ['PATH']
