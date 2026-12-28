"""One isolated progress database for all HTTP tests in this process."""

import atexit
import sqlite3
from unittest.mock import patch

# A second import of server reuses the already initialized module. Only create
# a connection when server actually calls connect, not at each mock setup.
connect = sqlite3.connect


def memory_db(*args, **kwargs):
    db = connect(":memory:")
    atexit.register(db.close)
    return db


with patch("sqlite3.connect", side_effect=memory_db):
    import server

__all__ = ["server"]
