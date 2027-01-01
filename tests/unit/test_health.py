from collections.abc import Generator

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app


class FakeHealthySession:
    def execute(self, _statement: object) -> None:
        return None


class FakeBrokenSession:
    def execute(self, _statement: object) -> None:
        raise RuntimeError("database connection failed")


def test_root() -> None:
    client = TestClient(app)
    response = client.get("/")

    assert response.status_code == 200
    body = response.json()
    assert body["docs"] == "/docs"
    assert body["health"] == "/health"


def test_health_ok() -> None:
    def override_get_db() -> Generator[FakeHealthySession, None, None]:
        yield FakeHealthySession()

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_health_db_error() -> None:
    def override_get_db() -> Generator[FakeBrokenSession, None, None]:
        yield FakeBrokenSession()

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "error"
