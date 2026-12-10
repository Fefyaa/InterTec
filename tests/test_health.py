from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.database import get_db
from app.main import app


def test_health_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


def test_docs_and_openapi(client: TestClient) -> None:
    docs = client.get("/docs")
    assert docs.status_code == 200
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/health" in paths
    for resource in ("users", "projects", "labels", "tasks", "comments"):
        assert f"/v1/{resource}" in paths
        assert any(path.startswith(f"/v1/{resource}/") for path in paths)


def test_health_when_database_is_unreachable() -> None:
    bad_engine = create_engine(
        "postgresql+psycopg2://taskflow:taskflow@127.0.0.1:1/taskflow",
        poolclass=NullPool,
        connect_args={"connect_timeout": 2},
    )
    factory = sessionmaker(bind=bad_engine, autoflush=False, autocommit=False)

    def bad_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = bad_db
    try:
        with TestClient(app) as client:
            response = client.get("/health")
        assert response.status_code == 503
        assert response.json()["detail"] == "Database is unavailable"
    finally:
        app.dependency_overrides.clear()
        bad_engine.dispose()
