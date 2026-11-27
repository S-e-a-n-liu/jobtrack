"""Shared test fixtures.

Tests run against a real Postgres database (TEST_DATABASE_URL), the same way
CI does it with a Postgres service container. Each test starts with empty tables.
"""

import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://jobtrack:jobtrack@localhost:5432/jobtrack_test"
)
os.environ["ENABLE_REMINDER_WORKER"] = "false"
os.environ["LLM_API_KEY"] = ""  # tests never call a real LLM
os.environ["SMTP_HOST"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

get_settings.cache_clear()


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    names = ", ".join(t.name for t in reversed(Base.metadata.sorted_tables))
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def register_and_login(client: TestClient, email="sean@example.com", password="password123") -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": password, "full_name": "Sean"})
    assert r.status_code == 201, r.text
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def auth(client) -> dict:
    return register_and_login(client)


@pytest.fixture
def make_app(client, auth):
    def _make(**overrides):
        body = {"company": "Shopify", "role": "Backend Intern", **overrides}
        r = client.post("/api/applications", json=body, headers=auth)
        assert r.status_code == 201, r.text
        return r.json()

    return _make
