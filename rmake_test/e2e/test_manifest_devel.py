"""
Static checks of Warren's devel/manifest-devel.tsv, the toolchain delta that
prep-hosted-toolchain.sh (through Warren's commit-devel.sh) commits to
localhost@bootstrap:fc45-devel.  The file is Warren's manifest format (no
comments), so its derivation is checked here: every line of the toolchain
(17 names) is the line of manifest.tsv except glibc-devel, which is pinned to
the runtime glibc of the hosted fc45 label, the cmake closure (8 more names)
is not in this test's local set, and the sysusers package that fc45's systemd
already provides is left out.  Needs no container capability, but needs the
Warren checkout at $DISTRO (default /distro, else ../warren next to the rmake
checkout): without it the whole module is skipped.
"""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
DISTRO = os.environ.get('DISTRO', '/distro')
if not os.path.isdir(DISTRO):
    DISTRO = os.path.join(HERE, '..', '..', '..', 'warren')
DEVEL = os.path.join(DISTRO, 'devel', 'manifest-devel.tsv')
pytestmark = pytest.mark.skipif(not os.path.exists(DEVEL),
                                reason='no warren checkout with devel/manifest-devel.tsv')
# the cmake closure added for building zlib-ng-compat from source
CMAKE = {'cmake', 'cmake-data', 'cmake-filesystem', 'emacs-filesystem',
         'jsoncpp', 'libuv', 'rhash', 'vim-filesystem'}
SHA = re.compile(r'[0-9a-f]{64}')


def _read(name):
    path = DEVEL if name == 'manifest-devel.tsv' else os.path.join(HERE, name)
    with open(path, newline='') as f:
        text = f.read()
    assert text.endswith('\n') and '\r' not in text
    rows = [line.split('\t') for line in text.split('\n')[:-1]]
    assert all(len(r) == 6 for r in rows)
    return {r[0]: r for r in rows}


def test_delta_is_a_subset_of_the_local_pins():
    full, devel = _read('manifest.tsv'), _read('manifest-devel.tsv')
    assert len(devel) == 17 + len(CMAKE)
    assert list(devel) == sorted(devel)
    for name, row in devel.items():
        assert SHA.fullmatch(row[5]), name
        if name in CMAKE:
            assert name not in full, name
        elif name != 'glibc-devel':
            assert row == full[name], name


def test_glibc_devel_matches_the_hosted_runtime_glibc():
    row = _read('manifest-devel.tsv')['glibc-devel']
    assert row[1:5] == ['0', '2.44', '2.fc45', 'aarch64']
    # the runtime label carries glibc 2.44-2, not the 2.44-3 of manifest.tsv
    assert _read('manifest.tsv')['glibc-devel'][3] != row[3]


def test_toolchain_names():
    devel = _read('manifest-devel.tsv')
    assert {'gcc', 'make', 'binutils', 'glibc-devel', 'cpp', 'cmake'} <= set(devel)
    assert 'systemd-standalone-sysusers' not in devel
    assert 'glibc' not in devel
