"""Shared test setup.

Environment variables are set BEFORE any `src` module is imported, so the app
runs against an in-memory mongomock database and a throwaway secret key.
"""
import os

os.environ["SECRET_KEY"] = "test-secret-key-for-unit-tests-0123456789-abcdef"
os.environ["MONGODB_URI"] = "mongomock://"
os.environ["COOKIE_SECURE"] = "false"
os.environ["ADMIN_EMAILS"] = "admin@example.com"

from datetime import timedelta  # noqa: E402

from src.services.rules import utc_now  # noqa: E402

import pytest  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _indexes():
    """Create the unique indexes once. Skipped for DB-free test runs."""
    try:
        from src.data.db import ensure_indexes
    except ImportError:  # pymongo/mongomock not installed
        yield
        return
    ensure_indexes()
    yield


@pytest.fixture(autouse=True)
def _clean_db():
    """Empty every collection before each test."""
    try:
        from src.data.db import bookings, events, users
    except ImportError:
        yield
        return
    for collection in (users, events, bookings):
        collection.delete_many({})
    yield


@pytest.fixture
def new_client():
    """Factory: every call returns a fresh client with its own cookie jar."""
    from fastapi.testclient import TestClient

    from main import app

    def factory():
        return TestClient(app)

    return factory


@pytest.fixture
def client(new_client):
    return new_client()


def future(days=7):
    return (utc_now() + timedelta(days=days)).replace(microsecond=0).isoformat() + "Z"


def event_payload(**overrides):
    payload = {
        "code": "CONC-001",
        "name": "Rock Night",
        "venue": "City Arena",
        "category": "concert",
        "date_time": future(7),
        "price": 25.5,
        "seats_available": 10,
    }
    payload.update(overrides)
    return payload


def register_and_login(client, email="user@example.com", password="password123", name="Test User"):
    reg = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    assert reg.status_code == 201, reg.text
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["user"]


@pytest.fixture
def admin(new_client):
    c = new_client()
    register_and_login(c, email="admin@example.com", name="Admin")
    return c


@pytest.fixture
def user(new_client):
    c = new_client()
    register_and_login(c, email="user@example.com")
    return c
