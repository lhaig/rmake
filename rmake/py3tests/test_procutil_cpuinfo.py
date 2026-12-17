"""getCpuInfo copes with /proc/cpuinfo layouts that lack a clock or model."""
from rmake.lib import procutil

ARM64 = """processor\t: 0
BogoMIPS\t: 50.00
Features\t: fp asimd
CPU implementer\t: 0x00
CPU part\t: 0x000

processor\t: 1
BogoMIPS\t: 50.00
CPU part\t: 0x000
"""

X86 = """processor\t: 0
model name\t: Test CPU @ 3.00GHz
cpu MHz\t\t: 2999.5
"""


def _read(monkeypatch, tmp_path, text):
    path = tmp_path / 'cpuinfo'
    path.write_text(text)
    real = open
    monkeypatch.setattr(procutil.os.path, 'exists', lambda p: True)
    monkeypatch.setattr('builtins.open',
                        lambda p, *a, **k: real(path if p == '/proc/cpuinfo'
                                                else p, *a, **k))
    return procutil.getCpuInfo()


def test_arm64_layout(monkeypatch, tmp_path):
    cpus = _read(monkeypatch, tmp_path, ARM64)
    assert [c.freq for c in cpus] == ['0', '0']
    assert [c.model for c in cpus] == ['0x000', '0x000']


def test_x86_layout(monkeypatch, tmp_path):
    cpus = _read(monkeypatch, tmp_path, X86)
    assert [(c.freq, c.model) for c in cpus] == [
        ('2999.5', 'Test CPU @ 3.00GHz')]
