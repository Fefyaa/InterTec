from fastapi.testclient import TestClient

from tests.helpers import create_label


def test_label_crud_and_default_color(client: TestClient) -> None:
    created = create_label(client)
    assert created["color"] == "#6b7280"

    custom = create_label(client, name="urgent", color="#FF00AA")
    assert custom["color"] == "#FF00AA"

    listing = client.get("/v1/labels")
    assert listing.status_code == 200
    assert {row["id"] for row in listing.json()} == {created["id"], custom["id"]}

    patched = client.patch(f"/v1/labels/{created['id']}", json={"color": "#112233"})
    assert patched.status_code == 200
    assert patched.json()["name"] == "bug"
    assert patched.json()["color"] == "#112233"

    deleted = client.delete(f"/v1/labels/{created['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/v1/labels/{created['id']}").status_code == 404


def test_label_not_found_duplicate_and_validation(client: TestClient) -> None:
    create_label(client, name="bug")
    duplicate = client.post("/v1/labels", json={"name": "bug"})
    assert duplicate.status_code == 409
    assert client.get("/v1/labels/999999").status_code == 404
    assert client.patch("/v1/labels/999999", json={"name": "x"}).status_code == 404
    assert client.delete("/v1/labels/999999").status_code == 404
    assert (
        client.post("/v1/labels", json={"name": "red", "color": "red"}).status_code
        == 422
    )
    assert (
        client.post("/v1/labels", json={"name": "short", "color": "#fff"}).status_code
        == 422
    )
    assert client.post("/v1/labels", json={}).status_code == 422
