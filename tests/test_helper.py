"""Shared tests data and helper functions."""

ALICE = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTEiLCJlbWFpbCI6ImFsaWNlQGV4YW1wbGUuY29tIn0.q3-bOsvHTjPq0CtuJ174WbKuIecGsTrYTU4BXzEC-F8"
BOB = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTIiLCJlbWFpbCI6ImJvYkBleGFtcGxlLmNvbSJ9.o96fkJzsbiF1YB7WZOCQPooDq3eVYenHTKaJaBneiII"
SECRET = "tech-interview-secret-2026"


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def create_note(client, token, title="Title", content="Content"):
    r = client.post("/notes", json={"title": title, "content": content}, headers=auth(token))
    assert r.status_code == 201
    return r.json()


def signup(client, email="carol@example.com", password="correct-horse"):
    return client.post("/auth/signup", json={"email": email, "password": password})


def login(client, email="carol@example.com", password="correct-horse"):
    return client.post("/auth/login", json={"email": email, "password": password})