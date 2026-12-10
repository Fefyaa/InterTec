from fastapi.testclient import TestClient

from tests.helpers import create_label, create_project, create_task, create_user


def test_task_crud_defaults_and_partial_update(client: TestClient) -> None:
    project = create_project(client)
    user = create_user(client)
    label = create_label(client)
    created = create_task(
        client,
        project["id"],
        assignee_id=user["id"],
        label_id=label["id"],
        description="Draft",
    )
    assert created["status"] == "open"
    assert created["priority"] == "medium"
    assert created["assignee_id"] == user["id"]
    assert created["label_id"] == label["id"]
    assert created["created_at"]
    assert created["updated_at"]

    assert client.get("/v1/tasks").status_code == 200
    assert client.get(f"/v1/tasks/{created['id']}").status_code == 200

    patched = client.patch(f"/v1/tasks/{created['id']}", json={"status": "done"})
    assert patched.status_code == 200
    body = patched.json()
    assert body["status"] == "done"
    assert body["title"] == "Prepare report"
    assert body["priority"] == "medium"
    assert body["description"] == "Draft"

    deleted = client.delete(f"/v1/tasks/{created['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/v1/tasks/{created['id']}").status_code == 404


def test_task_filters(client: TestClient) -> None:
    first = create_project(client, name="One")
    second = create_project(client, name="Two")
    open_task = create_task(client, first["id"], title="Open one")
    done_task = create_task(client, first["id"], title="Done one", status="done")
    other = create_task(client, second["id"], title="Open two", priority="high")

    by_project = client.get("/v1/tasks", params={"project_id": first["id"]})
    assert by_project.status_code == 200
    assert {row["id"] for row in by_project.json()} == {
        open_task["id"],
        done_task["id"],
    }

    by_status = client.get("/v1/tasks", params={"status": "open"})
    assert {row["id"] for row in by_status.json()} == {open_task["id"], other["id"]}

    both = client.get(
        "/v1/tasks",
        params={"project_id": first["id"], "status": "done"},
    )
    assert [row["id"] for row in both.json()] == [done_task["id"]]

    assert client.get("/v1/tasks", params={"status": "archived"}).status_code == 422


def test_task_not_found_validation_and_foreign_keys(client: TestClient) -> None:
    assert client.get("/v1/tasks/999999").status_code == 404
    assert client.patch("/v1/tasks/999999", json={"title": "X"}).status_code == 404
    assert client.delete("/v1/tasks/999999").status_code == 404
    assert client.post("/v1/tasks", json={"title": "No project"}).status_code == 422
    assert (
        client.post(
            "/v1/tasks",
            json={"project_id": 1, "title": "Bad status", "status": "closed"},
        ).status_code
        == 422
    )
    missing_project = client.post(
        "/v1/tasks",
        json={"project_id": 999999, "title": "Ghost"},
    )
    assert missing_project.status_code == 409

    project = create_project(client)
    bad_assignee = client.post(
        "/v1/tasks",
        json={"project_id": project["id"], "title": "Nobody", "assignee_id": 999999},
    )
    assert bad_assignee.status_code == 409
    bad_label = client.post(
        "/v1/tasks",
        json={"project_id": project["id"], "title": "No label", "label_id": 999999},
    )
    assert bad_label.status_code == 409
    server_fields = client.post(
        "/v1/tasks",
        json={
            "project_id": project["id"],
            "title": "Fixed id",
            "id": 8,
            "updated_at": "2020-01-01T00:00:00Z",
        },
    )
    assert server_fields.status_code == 422
