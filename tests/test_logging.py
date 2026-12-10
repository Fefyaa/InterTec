import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.config import Settings
from app.database import get_db
from app.log_config import setup_logging
from app.main import app
from tests.helpers import create_user


def test_log_level_defaults_to_info() -> None:
    assert Settings.model_fields["log_level"].default == "INFO"


def test_all_five_log_levels_are_emitted(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger="taskflow")
    setup_logging("DEBUG")
    try:
        assert client.get("/health").status_code == 200
        create_user(client, email="log@example.com", display_name="Log")
        missing = client.get("/v1/users/999999")
        assert missing.status_code == 404
        conflict = client.post(
            "/v1/users",
            json={"email": "log@example.com", "display_name": "Other"},
        )
        assert conflict.status_code == 409
        _check_unreachable_database(client)

        records = [record for record in caplog.records if record.name == "taskflow"]
        levels = {record.levelname for record in records}
        messages = " ".join(record.getMessage() for record in records)
        assert {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"} <= levels
        assert "opening database session" in messages
        assert "health check passed" in messages
        assert "transaction committed" in messages
        assert "not found" in messages
        assert "integrity conflict" in messages
        assert "database is unreachable" in messages
    finally:
        app.dependency_overrides.clear()
        setup_logging("INFO")


def _check_unreachable_database(client: TestClient) -> None:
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
        response = client.get("/health")
        assert response.status_code == 503
    finally:
        app.dependency_overrides.clear()
        bad_engine.dispose()
