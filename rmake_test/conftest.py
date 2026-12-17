"""pytest setup for rmake_test, run in the Conary devenv (devenv/run).

sys.path (/rmake, /src and /src/testharness) is set by /rmake/pytest.ini, so the
ported conary, conary_test, testrunner and testutils come from the conary
checkout and nothing is copied here.

Explicit build prerequisites (nothing here builds them):
    make -C /src/conary/lib/ext && make -C /src/conary_test
    env PYTHONPATH=/src:/rmake sh -c 'cd /rmake && make'
        (osutil.so, commands/chroothelper and rmake/constants.py)

The fork backstop matters more than for conary_test: the helpers fork the rMake
server, message bus and repositories.
"""

from conary_test.conftest import (  # noqa: F401
    pytest_collection_modifyitems, pytest_runtest_protocol)

# Modules that cannot be collected, each with the reason (repeated in
# BASELINE.md).
collect_ignore = []
