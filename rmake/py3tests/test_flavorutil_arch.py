"""flavorutil.getArch knows more instruction sets than the x86 family."""
import pytest

from conary.deps import deps
from rmake.lib import flavorutil


@pytest.mark.parametrize('flavor, arch', [
    ('is: x86_64', 'x86_64'),
    ('is: x86 x86_64', 'x86_64'),
    ('~X is: x86', 'x86'),
    ('is: aarch64', 'aarch64'),
    ('ssl is: aarch64', 'aarch64'),
    ('ssl', None),
])
def test_get_arch(flavor, arch):
    assert flavorutil.getArch(deps.parseFlavor(flavor)) == arch
