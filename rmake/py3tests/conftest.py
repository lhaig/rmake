"""Put the rMake checkout and the Conary checkout on sys.path.

In the devenv Conary is mounted at /src and rMake at /rmake; PYTHONPATH may
override either.
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RMAKE_ROOT = os.path.dirname(os.path.dirname(HERE))

for path in (RMAKE_ROOT, '/src'):
    if os.path.isdir(path) and path not in sys.path:
        sys.path.append(path)


@pytest.fixture
def jobDb(tmp_path):
    """An empty rMake database: tmp_path/rmake.db, contents in
    tmp_path/contents."""
    from rmake.db import database
    db = database.Database(('sqlite', str(tmp_path / 'rmake.db')),
                           str(tmp_path / 'contents'))
    db.loadSchema()
    return db
