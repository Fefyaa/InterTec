from fastapi.testclient import TestClient

from tests.helpers import create_project


def test_project_crud(client: TestClient) -> None:
    created = create_project(client, description="Quarterly")
    assert created["name"] == "Reports"
    assert created["description"] == "Quarterly"
    assert created["created_at"]

    assert client.get("/v1/projects").status_code == 200
    assert client.get(f"/v1/projects/{created['id']}").status_code == 200

    patched = client.patch(
        f"/v1/projects/{created['id']}",
        json={"name": "Archive"},
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Archive"
    assert patched.json()["description"] == "Quarterly"

    deleted = client.delete(f"/v1/projects/{created['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/v1/projects/{created['id']}").status_code == 404


def test_project_not_found_and_validation(client: TestClient) -> None:
    assert client.get("/v1/projects/999999").status_code == 404
    assert client.patch("/v1/projects/999999", json={"name": "X"}).status_code == 404
    assert client.delete("/v1/projects/999999").status_code == 404
    assert client.post("/v1/projects", json={}).status_code == 422
    assert client.post("/v1/projects", json={"name": ""}).status_code == 422
    assert (
        client.post(
            "/v1/projects",
            json={"name": "Reports", "id": 3},
        ).status_code
        == 422
    )


def test_project_description_can_be_empty(client: TestClient) -> None:
    created = create_project(client)
    assert created["description"] is None
