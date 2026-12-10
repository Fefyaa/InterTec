from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from app.database import engine
from tests.helpers import create_project, create_task


def test_exactly_five_application_tables() -> None:
    names = set(inspect(engine).get_table_names())
    assert names == {
        "users",
        "projects",
        "labels",
        "tasks",
        "comments",
        "alembic_version",
    }


def test_column_contract() -> None:
    inspector = inspect(engine)
    expected = {
        "users": ["id", "email", "display_name", "role", "created_at"],
        "projects": ["id", "name", "description", "created_at"],
        "labels": ["id", "name", "color"],
        "tasks": [
            "id",
            "project_id",
            "assignee_id",
            "label_id",
            "title",
            "description",
            "status",
            "priority",
            "created_at",
            "updated_at",
        ],
        "comments": ["id", "task_id", "author_id", "body", "created_at"],
    }
    nullable = {
        "projects": {"description"},
        "tasks": {"assignee_id", "label_id", "description"},
    }
    for table, columns in expected.items():
        reflected = inspector.get_columns(table)
        assert [column["name"] for column in reflected] == columns
        allowed_null = nullable.get(table, set())
        for column in reflected:
            if column["name"] == "id":
                continue
            assert column["nullable"] is (column["name"] in allowed_null)


def test_foreign_key_actions() -> None:
    inspector = inspect(engine)

    def actions(table: str) -> dict[str, tuple[str, str | None]]:
        found = {}
        for fk in inspector.get_foreign_keys(table):
            column = fk["constrained_columns"][0]
            ondelete = (fk.get("options") or {}).get("ondelete")
            if isinstance(ondelete, str):
                ondelete = ondelete.upper()
            found[column] = (fk["referred_table"], ondelete)
        return found

    assert actions("tasks") == {
        "project_id": ("projects", "CASCADE"),
        "assignee_id": ("users", "SET NULL"),
        "label_id": ("labels", "SET NULL"),
    }
    assert actions("comments") == {
        "task_id": ("tasks", "CASCADE"),
        "author_id": ("users", "RESTRICT"),
    }


def test_unique_and_check_constraints() -> None:
    inspector = inspect(engine)
    user_uniques = {
        tuple(item["column_names"])
        for item in inspector.get_unique_constraints("users")
    }
    label_uniques = {
        tuple(item["column_names"])
        for item in inspector.get_unique_constraints("labels")
    }
    assert ("email",) in user_uniques
    assert ("name",) in label_uniques

    checks = {
        table: {item["name"] for item in inspector.get_check_constraints(table)}
        for table in ("users", "labels", "tasks", "comments")
    }
    assert "ck_users_role" in checks["users"]
    assert "ck_labels_color" in checks["labels"]
    assert {"ck_tasks_status", "ck_tasks_priority"} <= checks["tasks"]
    assert "ck_comments_body_not_empty" in checks["comments"]


def test_updated_at_trigger(client: TestClient) -> None:
    project = create_project(client)
    task = create_task(client, project["id"])
    with engine.begin() as connection:
        connection.execute(
            text("ALTER TABLE tasks DISABLE TRIGGER tasks_set_updated_at")
        )
        connection.execute(
            text("UPDATE tasks SET updated_at = '2000-01-01T00:00:00Z' WHERE id = :id"),
            {"id": task["id"]},
        )
        connection.execute(
            text("ALTER TABLE tasks ENABLE TRIGGER tasks_set_updated_at")
        )

    response = client.patch(f"/v1/tasks/{task['id']}", json={"title": "Updated title"})
    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"
    assert not response.json()["updated_at"].startswith("2000-")


def test_alembic_revision() -> None:
    with engine.connect() as connection:
        version = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar()
    assert version == "001_initial"
