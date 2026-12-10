from fastapi.testclient import TestClient

from tests.helpers import (
    create_comment,
    create_label,
    create_project,
    create_task,
    create_user,
)


def test_deleting_project_removes_tasks_and_comments(client: TestClient) -> None:
    author = create_user(client)
    kept = create_user(client, email="grace@example.com", display_name="Grace")
    project = create_project(client)
    other = create_project(client, name="Kept")
    label = create_label(client)
    task = create_task(
        client, project["id"], assignee_id=author["id"], label_id=label["id"]
    )
    comment = create_comment(client, task["id"], author["id"])
    survivor = create_task(client, other["id"], title="Stays")

    deleted = client.delete(f"/v1/projects/{project['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/v1/tasks/{task['id']}").status_code == 404
    assert client.get(f"/v1/comments/{comment['id']}").status_code == 404
    assert client.get("/v1/comments", params={"task_id": task["id"]}).json() == []
    assert client.get(f"/v1/tasks/{survivor['id']}").status_code == 200
    assert client.get(f"/v1/users/{author['id']}").status_code == 200
    assert client.get(f"/v1/users/{kept['id']}").status_code == 200
    assert client.get(f"/v1/labels/{label['id']}").status_code == 200


def test_deleting_task_removes_comments(client: TestClient) -> None:
    author = create_user(client)
    project = create_project(client)
    task = create_task(client, project["id"])
    comment = create_comment(client, task["id"], author["id"])
    assert client.delete(f"/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/v1/comments/{comment['id']}").status_code == 404


def test_deleting_user_clears_assignee(client: TestClient) -> None:
    assignee = create_user(client)
    project = create_project(client)
    task = create_task(client, project["id"], assignee_id=assignee["id"])
    deleted = client.delete(f"/v1/users/{assignee['id']}")
    assert deleted.status_code == 204
    loaded = client.get(f"/v1/tasks/{task['id']}")
    assert loaded.status_code == 200
    assert loaded.json()["assignee_id"] is None


def test_deleting_user_with_comments_is_rejected(client: TestClient) -> None:
    author = create_user(client)
    project = create_project(client)
    task = create_task(client, project["id"], assignee_id=author["id"])
    comment = create_comment(client, task["id"], author["id"])
    rejected = client.delete(f"/v1/users/{author['id']}")
    assert rejected.status_code == 409
    assert client.get(f"/v1/users/{author['id']}").status_code == 200
    assert client.get(f"/v1/comments/{comment['id']}").status_code == 200
    assert client.get(f"/v1/tasks/{task['id']}").json()["assignee_id"] == author["id"]


def test_deleting_label_clears_task_label(client: TestClient) -> None:
    project = create_project(client)
    label = create_label(client)
    task = create_task(client, project["id"], label_id=label["id"])
    assert client.delete(f"/v1/labels/{label['id']}").status_code == 204
    loaded = client.get(f"/v1/tasks/{task['id']}")
    assert loaded.status_code == 200
    assert loaded.json()["label_id"] is None
    assert loaded.json()["project_id"] == project["id"]
