from pathlib import Path
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
SHARED_TYPES_PATH = ROOT_DIR / "packages" / "shared-types"
BACKEND_API_PATH = ROOT_DIR / "apps" / "backend-api"

for path in (SHARED_TYPES_PATH, BACKEND_API_PATH):
    path_str = str(path)
    if path_str not in sys.path:
        sys.path.insert(0, path_str)

from app.repositories import store


@pytest.fixture(autouse=True)
def reset_store():
    store.reset_for_tests()
    yield
