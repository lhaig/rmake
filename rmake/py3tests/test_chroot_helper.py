"""chroothelper builds, mounts /proc, runs inside a chroot and cleans up.

Needs root with CAP_SYS_ADMIN in the devenv container, so run it under
``devenv/run-rmake --root``. Anywhere else it skips.
"""
import os
import pwd
import re
import shutil
import subprocess
import tempfile

import pytest

from conftest import RMAKE_ROOT

CAP_SYS_ADMIN = 21
BUILD = '/build'


def _has_cap_sys_admin():
    with open('/proc/self/status') as fobj:
        for line in fobj:
            if line.startswith('CapEff:'):
                return bool(int(line.split()[1], 16) >> CAP_SYS_ADMIN & 1)
    return False


def _mounts_under(path):
    """Mount points equal to or below path, from /proc/mounts."""
    found = []
    with open('/proc/mounts') as fobj:
        for line in fobj:
            mnt = re.sub(r'\\([0-7]{3})', lambda m: chr(int(m.group(1), 8)),
                         line.split()[1])
            if mnt == path or mnt.startswith(path + '/'):
                found.append(mnt)
    return found


def _ldd(binary):
    out = subprocess.run(['ldd', binary], stdout=subprocess.PIPE,
                         stdin=subprocess.DEVNULL, universal_newlines=True,
                         check=True).stdout
    paths = set()
    for tok in out.split():
        if tok.startswith('/'):
            paths.add(tok)
    return paths


def _install(root, path):
    dest = root + path
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if not os.path.exists(dest):
        shutil.copy2(path, dest)


@pytest.fixture
def helper(tmp_path):
    if not _has_cap_sys_admin():
        pytest.skip('needs root with CAP_SYS_ADMIN '
                    '(run under devenv/run-rmake --root)')
    if os.getuid() != 0:
        pytest.skip('needs root with CAP_SYS_ADMIN '
                    '(run under devenv/run-rmake --root)')
    if not os.path.exists('/.dockerenv') or not os.path.isdir(BUILD):
        pytest.skip('only runs inside the devenv container')
    if shutil.which('cc') is None:
        pytest.skip('needs cc to build chroothelper')
    cmds = os.path.join(RMAKE_ROOT, 'commands')
    if not os.path.exists(os.path.join(cmds, 'chroothelper.h')):
        pytest.skip('run make -C commands chroothelper.h first')
    exe = str(tmp_path / 'chroothelper')
    subprocess.run(['cc', '-O2', '-o', exe,
                    os.path.join(cmds, 'chroothelper.c'), '-I' + cmds,
                    '-lcap'], stdin=subprocess.DEVNULL, check=True)
    # Safe only because of the /.dockerenv guard: the --rm container's
    # /etc/passwd is thrown away.
    for name in ('rmake', 'rmake-chroot'):
        try:
            pwd.getpwnam(name)
        except KeyError:
            subprocess.run(['useradd', '-r', '-U', name],
                           stdin=subprocess.DEVNULL, check=True)
    return exe


def _populate(chroot):
    for sub in ('dev', 'proc', 'tmp', 'usr/bin', 'root'):
        os.makedirs(os.path.join(chroot, sub), exist_ok=True)
    needed = set()
    for exe in ('/usr/bin/true', '/usr/bin/bash'):
        needed.add(exe)
        needed |= _ldd(exe)
    for path in needed:
        _install(chroot, path)
    os.symlink('bash', chroot + '/usr/bin/sh')
    os.symlink('usr/bin', chroot + '/bin')
    with open(chroot + '/usr/bin/conary', 'w') as fobj:
        fobj.write('#!/usr/bin/true\n')
    os.chmod(chroot + '/usr/bin/conary', 0o755)
    with open(chroot + '/root/tagscripts', 'w') as fobj:
        fobj.write('test -r /proc/self/status && /bin/true '
                   '&& echo ok > /root/marker\n')


def test_chroot_mounts_proc_runs_and_cleans_up(helper):
    parent = tempfile.mkdtemp(prefix='rmake-chroot-test-', dir=BUILD)
    chroot = os.path.join(parent, 'root')
    try:
        os.chmod(parent, 0o700)
        os.mkdir(chroot)
        _populate(chroot)
        subprocess.run(['chown', '-R', 'rmake:rmake', parent], check=True,
                       stdin=subprocess.DEVNULL)
        run = subprocess.run(
            [helper, '--no-chroot-user', chroot, '/sock'],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
        assert run.returncode == 0, run.stderr
        assert 'Using interpreter /usr/bin/true' in run.stderr
        with open(chroot + '/root/marker') as fobj:
            assert fobj.read().strip() == 'ok'
        clean = subprocess.run(
            [helper, '--clean', chroot], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True, timeout=120)
        assert clean.returncode == 0, clean.stderr
        assert _mounts_under(chroot) == []
    finally:
        leftovers = _mounts_under(parent)
        for mnt in sorted(leftovers, key=len, reverse=True):
            subprocess.run(['umount', '-l', mnt], stdin=subprocess.DEVNULL)
        leftovers = _mounts_under(parent)
        if leftovers:
            pytest.fail('mounts left under %s: %s' % (parent, leftovers))
        shutil.rmtree(parent, ignore_errors=True)
