from fastapi.testclient import TestClient


def create_user(
    client: TestClient,
    email: str = "ada@example.com",
    display_name: str = "Ada",
    **extra: object,
) -> dict:
    payload = {"email": email, "display_name": display_name, **extra}
    response = client.post("/v1/users", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def create_project(
    client: TestClient,
    name: str = "Reports",
    **extra: object,
) -> dict:
    response = client.post("/v1/projects", json={"name": name, **extra})
    assert response.status_code == 201, response.text
    return response.json()


def create_label(
    client: TestClient,
    name: str = "bug",
    **extra: object,
) -> dict:
    response = client.post("/v1/labels", json={"name": name, **extra})
    assert response.status_code == 201, response.text
    return response.json()


def create_task(client: TestClient, project_id: int, **extra: object) -> dict:
    payload = {"project_id": project_id, "title": "Prepare report", **extra}
    response = client.post("/v1/tasks", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def create_comment(
    client: TestClient,
    task_id: int,
    author_id: int,
    body: str = "Looks consistent",
    **extra: object,
) -> dict:
    payload = {"task_id": task_id, "author_id": author_id, "body": body, **extra}
    response = client.post("/v1/comments", json=payload)
    assert response.status_code == 201, response.text
    return response.json()
