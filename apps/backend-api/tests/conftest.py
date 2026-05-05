import os
from pathlib import Path

import pytest

# Resolve DB path before importing the app so SQLAlchemy binds to the test file.
_ROOT = Path(__file__).resolve().parents[1]
_DATA = _ROOT / "data"
_DATA.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{_DATA / 'test_backend_api.db'}"

from fastapi.testclient import TestClient

from app.db.session import init_db
from app.main import app

init_db()


@pytest.fixture()
def client() -> TestClient:
    init_db()
    with TestClient(app) as t:
        yield t
