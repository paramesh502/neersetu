"""Every test session uses a fresh SQLite file and never calls the LLM."""
import os
import tempfile

_db = os.path.join(tempfile.mkdtemp(prefix="neersetu-test-"), "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"
os.environ["GROQ_API_KEY"] = ""          # rule-based paths only: deterministic, offline

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from main import app
    with TestClient(app) as c:      # runs lifespan: create tables + seed demo farmers
        yield c
