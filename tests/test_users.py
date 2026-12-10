from fastapi.testclient import TestClient

from tests.helpers import create_user


def test_user_crud_and_default_role(client: TestClient) -> None:
    created = create_user(client)
    assert created["role"] == "operator"
    assert isinstance(created["id"], int)
    assert created["created_at"]

    listing = client.get("/v1/users")
    assert listing.status_code == 200
    assert [row["id"] for row in listing.json()] == [created["id"]]

    one = client.get(f"/v1/users/{created['id']}")
    assert one.status_code == 200
    assert one.json()["email"] == "ada@example.com"

    patched = client.patch(
        f"/v1/users/{created['id']}",
        json={"display_name": "Ada Lovelace", "role": "admin"},
    )
    assert patched.status_code == 200
    body = patched.json()
    assert body["display_name"] == "Ada Lovelace"
    assert body["role"] == "admin"
    assert body["email"] == created["email"]
    assert body["id"] == created["id"]

    deleted = client.delete(f"/v1/users/{created['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/v1/users/{created['id']}").status_code == 404


def test_user_not_found(client: TestClient) -> None:
    assert client.get("/v1/users/999999").status_code == 404
    assert (
        client.patch("/v1/users/999999", json={"display_name": "X"}).status_code == 404
    )
    assert client.delete("/v1/users/999999").status_code == 404


def test_duplicate_email_is_conflict(client: TestClient) -> None:
    create_user(client, email="ada@example.com")
    again = client.post(
        "/v1/users",
        json={"email": "ada@example.com", "display_name": "Other"},
    )
    assert again.status_code == 409
    second = create_user(client, email="grace@example.com", display_name="Grace")
    conflict = client.patch(
        f"/v1/users/{second['id']}",
        json={"email": "ada@example.com"},
    )
    assert conflict.status_code == 409


def test_user_validation(client: TestClient) -> None:
    missing = client.post("/v1/users", json={"email": "ada@example.com"})
    assert missing.status_code == 422
    bad_email = client.post(
        "/v1/users",
        json={"email": "not-an-email", "display_name": "Ada"},
    )
    assert bad_email.status_code == 422
    bad_role = client.post(
        "/v1/users",
        json={"email": "ada@example.com", "display_name": "Ada", "role": "owner"},
    )
    assert bad_role.status_code == 422
    server_fields = client.post(
        "/v1/users",
        json={
            "email": "ada@example.com",
            "display_name": "Ada",
            "id": 5,
            "created_at": "2020-01-01T00:00:00Z",
        },
    )
    assert server_fields.status_code == 422
