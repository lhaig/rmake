"""
End-to-end single-host build: rmake-server on a Unix socket, a one-C-file
recipe built in a chroot populated from a local Conary repository, committed
and listed by ``conary rq``.

The flow is driven by driver.sh, always in local mode (E2E_REPO=local, hosted
variables removed from its environment; test_e2e_hosted.py covers hosted).
It needs CAP_SYS_ADMIN (chroothelper unshares and mounts) and root, so the
test is skipped when CAP_SYS_ADMIN is not in the effective set of this
process. Run it with

    devenv/run-rmake --root sh -c 'cd /scratch && python3 -m pytest \
        -c /rmake/pytest.ini /rmake/rmake_test/e2e'
"""
import os
import re
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
CAP_SYS_ADMIN = 21


def _hasCapSysAdmin():
    try:
        with open('/proc/self/status') as f:
            for line in f:
                if line.startswith('CapEff:'):
                    return bool(int(line.split()[1], 16) >> CAP_SYS_ADMIN & 1)
    except OSError:
        pass
    return False


pytestmark = pytest.mark.skipif(
        not _hasCapSysAdmin(),
        reason='needs CAP_SYS_ADMIN for chroot builds (devenv/run-rmake --root)')


# Variables that make driver.sh / Warren's lib/repo.sh behave as hosted.
HOSTED_ONLY = ('REPO_URL', 'REPO_MODE', 'REPO_CA', 'REPO_PWFILE', 'REPO_USER')


def _localEnv(environ=None):
    """The environment for a local-mode driver run."""
    env = {k: v for k, v in (os.environ if environ is None else environ).items()
            if k not in HOSTED_ONLY}
    env['E2E_REPO'] = 'local'
    return env


def _driver(env):
    proc = subprocess.run(['bash', os.path.join(HERE, 'driver.sh')],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, timeout=3300, env=env)
    return proc.returncode, proc.stdout


def _runDriver(environ=None):
    return _driver(_localEnv(environ))


@pytest.fixture(scope='module')
def driverOutput():
    return _runDriver()


def _markers(out):
    return {line.split(': ', 1)[0][len('E2E '):]: line.split(': ', 1)[1]
            for line in out.splitlines() if line.startswith('E2E ')}


@pytest.mark.timeout(3600)
def test_driver_succeeds(driverOutput):
    rc, out = driverOutput
    assert rc == 0, out[-6000:]


@pytest.mark.timeout(3600)
def test_ping(driverOutput):
    assert 'ping' in _markers(driverOutput[1]), driverOutput[1][-6000:]


@pytest.mark.timeout(3600)
def test_job_built_in_chroot(driverOutput):
    m = _markers(driverOutput[1])
    assert m.get('state') == 'Built', driverOutput[1][-6000:]
    assert 'chroot' in m, 'the build did not run in a chroot'


@pytest.mark.timeout(3600)
def test_commit_and_rq(driverOutput):
    m = _markers(driverOutput[1])
    # Upstream version 1.0, label localhost@rmake:e2e, one binary build.  The
    # source count is not pinned: the repository outlives a run, so a rerun
    # commits 1.0-2-1 on top of 1.0-1-1.  What matters is that rq lists
    # exactly the version rmake commit reported.
    rq = m.get('rq', '')
    assert re.fullmatch(r'localhost@rmake:e2e/1\.0-\d+-1', rq), driverOutput[1][-6000:]
    assert m.get('committed') == '/' + rq, driverOutput[1][-6000:]


@pytest.mark.timeout(3600)
def test_node_registers_and_builds(driverOutput):
    """US-007: the build node registers under its configured name and the
    job runs on it."""
    m = _markers(driverOutput[1])
    assert m.get('node-name') == 'e2e-node', driverOutput[1][-6000:]
    assert m.get('node-build') == 'e2e-node', driverOutput[1][-6000:]


@pytest.mark.timeout(3600)
def test_message_bus_is_bound_to_loopback(driverOutput):
    bind = _markers(driverOutput[1]).get('bus-bind', '')
    assert bind.startswith('127.0.0.1:50900'), driverOutput[1][-6000:]


@pytest.mark.timeout(3600)
def test_node_loss_fails_the_job_and_the_server_survives(driverOutput):
    m = _markers(driverOutput[1])
    assert 'e2e-node' in m.get('node-loss-failure', ''), driverOutput[1][-6000:]
    assert m.get('node-loss') == 'ok', driverOutput[1][-6000:]
