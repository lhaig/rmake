"""
End-to-end single-host build against Warren's hosted repository (the
conary-repo VM): the C hello package is built with its runtime requirements
from the capsules on localhost@bootstrap:fc45 and its toolchain (gcc, make,
binutils, glibc-devel, ...) from localhost@bootstrap:fc45-devel, which
prep-hosted-toolchain.sh fills.  The result is committed to
localhost@rmake:e2e, and the repository is only ever reached over verified
TLS.  Run it like test_e2e.py:

    devenv/run-rmake --root sh -c 'cd /scratch && python3 -m pytest \
        -c /rmake/pytest.ini /rmake/rmake_test/e2e/test_e2e_hosted.py'

driver.sh E2E_REPO=hosted does the work.  The module is skipped when
CAP_SYS_ADMIN is missing, when the VM's CA or admin password file is not
mounted at /distro/work/repo-vm, or when nothing accepts a TCP connection at
the repository's address (driver.sh exits 77 for the last two as well).  A TLS
or login failure with the right CA is a failure, not a skip.

The checks that matter most: with a different CA the build fails with a
certificate error (there is no option to turn verification off), and the
repository password is in neither argv, nor rMake's logs, nor the job
database.
"""
import os
import re
import socket
import subprocess
import urllib.parse

import pytest

from test_e2e import HERE, _hasCapSysAdmin, _markers

VM_DIR = '/distro/work/repo-vm'
REPO_URL = os.environ.get('REPO_URL',
                          'https://host.docker.internal:8443/conary/')


def _skipReason():
    if not _hasCapSysAdmin():
        return 'needs CAP_SYS_ADMIN for chroot builds (devenv/run-rmake --root)'
    for name in ('ca.crt', 'admin-password'):
        path = os.path.join(VM_DIR, name)
        if not (os.path.isfile(path) and os.path.getsize(path)):
            return '%s is missing: the hosted repository VM is not set up' % path
    parts = urllib.parse.urlsplit(REPO_URL)
    try:
        socket.create_connection((parts.hostname, parts.port or 443),
                                 timeout=5).close()
    except OSError as err:
        return 'the hosted repository %s is unreachable: %s' % (REPO_URL, err)
    return None


@pytest.fixture(scope='module')
def driverOutput():
    reason = _skipReason()
    if reason:
        pytest.skip(reason)
    env = dict(os.environ, E2E_REPO='hosted', REPO_URL=REPO_URL)
    proc = subprocess.run(['bash', os.path.join(HERE, 'driver.sh')],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, timeout=3300, env=env)
    if proc.returncode == 77:
        pytest.skip('hosted repository not available:\n' + proc.stdout[-600:])
    return proc.returncode, proc.stdout


def _tail(driverOutput):
    return driverOutput[1][-30000:]


@pytest.mark.timeout(3600)
def test_driver_succeeds(driverOutput):
    assert driverOutput[0] == 0, _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_built_in_chroot(driverOutput):
    m = _markers(driverOutput[1])
    assert m.get('state') == 'Built', _tail(driverOutput)
    assert 'chroot' in m


@pytest.mark.timeout(3600)
def test_commit_is_listed_with_full_versions(driverOutput):
    m = _markers(driverOutput[1])
    rq = m.get('rq', '')
    assert re.fullmatch(r'localhost@rmake:e2e/1\.0-\d+-1', rq), _tail(driverOutput)
    assert m.get('rqfull') == '/' + rq, _tail(driverOutput)
    assert m.get('committed') == '/' + rq, _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_build_requirements_come_from_the_hosted_capsules(driverOutput):
    m = _markers(driverOutput[1])
    assert int(m.get('buildreqs-bootstrap', '0')) > 0, _tail(driverOutput)
    assert 'localhost@bootstrap:fc45' in m.get('buildreqs-bash', ''), _tail(driverOutput)
    # the conary that cooks in the chroot is the one built from this checkout
    assert 'localhost@rmake:support' in m.get('buildreqs-conary', ''), _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_toolchain_comes_from_the_devel_label(driverOutput):
    m = _markers(driverOutput[1])
    assert int(m.get('buildreqs-devel', '0')) > 0, _tail(driverOutput)
    assert 'localhost@bootstrap:fc45-devel/' in m.get('buildreqs-gcc', ''), _tail(driverOutput)
    # runtime packages resolve to fc45: glibc is never taken from the devel label
    assert 'localhost@bootstrap:fc45/' in m.get('buildreqs-glibc', ''), _tail(driverOutput)
    assert 'fc45-devel' in m.get('buildreqs-glibc-devel', ''), _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_wrong_ca_fails_with_a_certificate_error(driverOutput):
    # the proxy is the failing side: the error is in its own log
    wrong = _markers(driverOutput[1]).get('wrongca', '')
    assert re.fullmatch(
        r'proxy\.log: (CERTIFICATE_VERIFY_FAILED|certificate verify failed)',
        wrong), _tail(driverOutput)


@pytest.mark.timeout(3600)
@pytest.mark.parametrize('where', ['argv', 'logs', 'db', 'bus', 'rpc'])
def test_password_does_not_leak(driverOutput, where):
    assert _markers(driverOutput[1]).get('leak-' + where) == '0', _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_bootstrap_label_unchanged(driverOutput):
    assert _markers(driverOutput[1]).get('bootstrap') == 'unchanged', _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_proxy_marker(driverOutput):
    assert re.match(r'(used|bypassed)', _markers(driverOutput[1]).get('proxy', '')), \
        _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_group_bootstrap_unchanged(driverOutput):
    assert _markers(driverOutput[1]).get('group-bootstrap') == 'unchanged', _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_bus_tap_saw_the_build_commands(driverOutput):
    """The zero in leak-bus means something: the tap captured build commands
    with their job configuration."""
    m = _markers(driverOutput[1])
    assert re.match(r'[1-9]\d* build commands', m.get('bus-captured', '')), _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_repository_info_returns_only_the_internal_account(driverOutput):
    assert _markers(driverOutput[1]).get('rpc-users') == '1', _tail(driverOutput)


@pytest.mark.timeout(3600)
def test_node_registers_builds_and_the_bus_is_loopback(driverOutput):
    m = _markers(driverOutput[1])
    assert m.get('node-name') == 'e2e-node', _tail(driverOutput)
    assert m.get('node-build') == 'e2e-node', _tail(driverOutput)
    assert m.get('bus-bind', '').startswith('127.0.0.1:50900'), _tail(driverOutput)
