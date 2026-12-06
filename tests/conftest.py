import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["II_LIVE"] = "0"
os.environ["II_PROVIDERS"] = "fake"
os.environ["II_WORKER_SLEEP"] = "0"

from ii import db  # noqa: E402


@pytest.fixture
def conn(tmp_path):
    c = db.connect(str(tmp_path / "test.sqlite3"))
    yield c
    c.close()
