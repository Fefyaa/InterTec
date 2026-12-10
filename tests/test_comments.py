from fastapi.testclient import TestClient

from tests.helpers import create_comment, create_project, create_task, create_user


def test_comment_crud_and_filter(client: TestClient) -> None:
    author = create_user(client)
    other = create_user(client, email="grace@example.com", display_name="Grace")
    project = create_project(client)
    task = create_task(client, project["id"])
    second = create_task(client, project["id"], title="Second")
    first = create_comment(client, task["id"], author["id"], body="First note")
    another = create_comment(client, task["id"], other["id"], body="Second note")
    elsewhere = create_comment(client, second["id"], author["id"], body="Other task")

    listing = client.get("/v1/comments")
    assert listing.status_code == 200
    assert len(listing.json()) == 3

    filtered = client.get("/v1/comments", params={"task_id": task["id"]})
    assert filtered.status_code == 200
    assert {row["id"] for row in filtered.json()} == {first["id"], another["id"]}
    assert elsewhere["id"] not in {row["id"] for row in filtered.json()}

    one = client.get(f"/v1/comments/{first['id']}")
    assert one.status_code == 200
    assert one.json()["body"] == "First note"

    patched = client.patch(f"/v1/comments/{first['id']}", json={"body": "Rewritten"})
    assert patched.status_code == 200
    assert patched.json()["body"] == "Rewritten"
    assert patched.json()["author_id"] == author["id"]

    deleted = client.delete(f"/v1/comments/{first['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/v1/comments/{first['id']}").status_code == 404


def test_comment_not_found_validation_and_foreign_keys(client: TestClient) -> None:
    assert client.get("/v1/comments/999999").status_code == 404
    assert client.patch("/v1/comments/999999", json={"body": "X"}).status_code == 404
    assert client.delete("/v1/comments/999999").status_code == 404
    assert client.get("/v1/comments", params={"task_id": "abc"}).status_code == 422
    assert (
        client.post(
            "/v1/comments",
            json={"task_id": 1, "author_id": 1, "body": ""},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/v1/comments",
            json={"task_id": 1, "author_id": 1},
        ).status_code
        == 422
    )

    author = create_user(client)
    project = create_project(client)
    task = create_task(client, project["id"])
    bad_task = client.post(
        "/v1/comments",
        json={"task_id": 999999, "author_id": author["id"], "body": "Missing task"},
    )
    assert bad_task.status_code == 409
    bad_author = client.post(
        "/v1/comments",
        json={"task_id": task["id"], "author_id": 999999, "body": "Missing author"},
    )
    assert bad_author.status_code == 409
