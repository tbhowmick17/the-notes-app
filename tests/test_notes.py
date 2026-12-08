"""Notes CRUD, data isolation between users, and input validation."""
import pytest

from tests.test_helper import ALICE, BOB, auth, create_note


# ---------- CRUD happy path ----------

def test_crud_flow(client):
    note = create_note(client, ALICE, "Shopping", "Milk")
    note_id = note["id"]

    assert client.get(f"/notes/{note_id}", headers=auth(ALICE)).json()["title"] == "Shopping"
    assert len(client.get("/notes", headers=auth(ALICE)).json()) == 1

    r = client.put(f"/notes/{note_id}", json={"title": "Groceries", "content": "Eggs"}, headers=auth(ALICE))
    assert r.status_code == 200 and r.json()["title"] == "Groceries"

    assert client.delete(f"/notes/{note_id}", headers=auth(ALICE)).status_code == 204
    assert client.get(f"/notes/{note_id}", headers=auth(ALICE)).status_code == 404


# ---------- Data isolation (the key requirement) ----------

def test_user_cannot_see_other_users_notes(client):
    create_note(client, ALICE, "Alice secret")
    assert client.get("/notes", headers=auth(BOB)).json() == []


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_user_cannot_access_other_users_note_by_id(client, method):
    note_id = create_note(client, ALICE)["id"]
    kwargs = {"json": {"title": "hacked", "content": "x"}} if method == "put" else {}

    r = getattr(client, method)(f"/notes/{note_id}", headers=auth(BOB), **kwargs)
    assert r.status_code == 404  # 404, not 403: don't reveal the note exists

    # Alice's note is untouched
    assert client.get(f"/notes/{note_id}", headers=auth(ALICE)).json()["title"] == "Title"


def test_owner_cannot_be_set_from_request_body(client):
    r = client.post("/notes", json={"title": "t", "content": "c", "owner_id": "user-2"}, headers=auth(ALICE))
    assert r.status_code == 201
    assert client.get("/notes", headers=auth(BOB)).json() == []


def test_notes_require_authentication(client):
    assert client.get("/notes").status_code == 401


# ---------- Validation ----------

def test_empty_title_is_rejected(client):
    r = client.post("/notes", json={"title": "", "content": "x"}, headers=auth(ALICE))
    assert r.status_code == 422