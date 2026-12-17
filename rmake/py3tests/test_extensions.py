"""Tests for the rMake native helpers: osutil (C) and pycap (ctypes)."""
import os
import subprocess
import sys

import pytest

from rmake.py3tests import conftest

ENV = dict(os.environ)
ENV['PYTHONPATH'] = os.pathsep.join(
    [conftest.RMAKE_ROOT] + [x for x in sys.path if x])


def run_py(code):
    return subprocess.run([sys.executable, '-c', code], env=ENV,
                          capture_output=True, text=True)


def test_setproctitle_changes_cmdline():
    code = (
        "from rmake.lib import osutil\n"
        "osutil.setproctitle('rmake-test-title')\n"
        "print(open('/proc/self/cmdline', 'rb').read().rstrip(b'\\0')"
        ".decode())\n"
        "print(open('/proc/self/comm').read().strip())\n")
    r = run_py(code)
    assert r.returncode == 0, r.stderr
    cmdline, comm = r.stdout.splitlines()
    assert cmdline == 'rmake-test-title'
    assert comm == 'rmake-test-titl'


def test_pycap_get_proc_returns_text():
    from rmake.lib import pycap
    text = pycap.cap_get_proc()
    assert isinstance(text, str)
    assert '=' in text or 'cap_' in text


def test_pycap_set_keepcaps_returns_none():
    from rmake.lib import pycap
    assert pycap.set_keepcaps(False) is None


def test_pycap_set_proc_roundtrip():
    from rmake.lib import pycap
    current = pycap.cap_get_proc()
    assert pycap.cap_set_proc(current) is None


def test_pycap_bogus_text_raises_oserror():
    from rmake.lib import pycap
    with pytest.raises(OSError) as ei:
        pycap.cap_set_proc('not a capability text')
    assert ei.value.errno is not None


def test_compileall():
    r = subprocess.run(
        [sys.executable, '-m', 'compileall', '-q', 'rmake', 'rmake_plugins',
         'rmake_test', 'commands'], cwd=conftest.RMAKE_ROOT,
        capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
