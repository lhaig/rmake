"""Tests for the rmake_test harness pieces that run on Python 3: the chroot
capability skip, and the per-module table of rmake_test/triage.py."""

import os
import subprocess
import sys
import textwrap

import pytest

from rmake_test import rmakehelp

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))


def _status(tmp_path, capeff):
    path = tmp_path / 'status'
    path.write_text('Name:\tx\nCapEff:\t%016x\nCapBnd:\tffffffffffffffff\n'
                    % capeff)
    return str(path)


@pytest.mark.parametrize('caps, missing', [
    (0, ['CAP_SYS_ADMIN', 'CAP_SYS_CHROOT']),
    (1 << 18, ['CAP_SYS_ADMIN']),
    (1 << 21, ['CAP_SYS_CHROOT']),
])
def test_requireChrootPrivileges_skips_naming_capability(tmp_path, caps,
                                                         missing):
    with pytest.raises(rmakehelp.testhelp.SkipTestException) as err:
        rmakehelp.requireChrootPrivileges(_status(tmp_path, caps))
    for name in missing:
        assert name in str(err.value)
    for name in {'CAP_SYS_ADMIN', 'CAP_SYS_CHROOT'} - set(missing):
        assert name not in str(err.value)


def test_requireChrootPrivileges_passes_with_both(tmp_path):
    rmakehelp.requireChrootPrivileges(
        _status(tmp_path, (1 << 18) | (1 << 21)))


def test_requireChrootPrivileges_unreadable_status_skips(tmp_path):
    with pytest.raises(rmakehelp.testhelp.SkipTestException):
        rmakehelp.requireChrootPrivileges(str(tmp_path / 'missing'))


def test_triage_module_table(tmp_path):
    xml = textwrap.dedent('''\
        <testsuites><testsuite>
        <testcase classname="a.b" name="t1"/>
        <testcase classname="a.b" name="t2"><failure message="x">
        Traceback (most recent call last):
          File "/rmake/rmake/foo.py", line 3, in bar
        ValueError: boom
        </failure></testcase>
        <testcase classname="a.b" name="t3"><skipped message="needs CAP_SYS_ADMIN"/></testcase>
        </testsuite></testsuites>''')
    (tmp_path / 'rmake_test_unit_test_a.xml').write_text(xml)
    out = subprocess.run(
        [sys.executable, os.path.join(ROOT, 'rmake_test', 'triage.py'),
         str(tmp_path)], capture_output=True, text=True, check=True).stdout
    row = [ln for ln in out.splitlines()
           if ln.startswith('| rmake_test_unit_test_a ')]
    assert row, out
    assert [c.strip() for c in row[0].strip('|').split('|')] == \
        ['rmake_test_unit_test_a', '1', '1', '1', '0']
    assert 'rmake/foo.py:bar' in out
    assert 'needs CAP_SYS_ADMIN' in out
