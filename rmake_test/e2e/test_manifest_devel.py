"""
Static checks of manifest-devel.tsv, the toolchain delta that
prep-hosted-toolchain.sh commits to localhost@bootstrap:fc45-devel.  The file
is Warren's manifest format (no comments), so its derivation is checked here:
every line but glibc-devel is the line of manifest.tsv, glibc-devel is pinned
to the runtime glibc of the hosted fc45 label, and the sysusers package that
fc45's systemd already provides is left out.  Needs no container capability.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SHA = re.compile(r'[0-9a-f]{64}')


def _read(name):
    with open(os.path.join(HERE, name), newline='') as f:
        text = f.read()
    assert text.endswith('\n') and '\r' not in text
    rows = [line.split('\t') for line in text.split('\n')[:-1]]
    assert all(len(r) == 6 for r in rows)
    return {r[0]: r for r in rows}


def test_delta_is_a_subset_of_the_local_pins():
    full, devel = _read('manifest.tsv'), _read('manifest-devel.tsv')
    assert len(devel) == 17
    assert list(devel) == sorted(devel)
    for name, row in devel.items():
        assert SHA.fullmatch(row[5]), name
        if name != 'glibc-devel':
            assert row == full[name], name


def test_glibc_devel_matches_the_hosted_runtime_glibc():
    row = _read('manifest-devel.tsv')['glibc-devel']
    assert row[1:5] == ['0', '2.44', '2.fc45', 'aarch64']
    # the runtime label carries glibc 2.44-2, not the 2.44-3 of manifest.tsv
    assert _read('manifest.tsv')['glibc-devel'][3] != row[3]


def test_toolchain_names():
    devel = _read('manifest-devel.tsv')
    assert {'gcc', 'make', 'binutils', 'glibc-devel', 'cpp'} <= set(devel)
    assert 'systemd-standalone-sysusers' not in devel
    assert 'glibc' not in devel
