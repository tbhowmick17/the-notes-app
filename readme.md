# The Notes App API

A multi-user note-taking REST API built with **FastAPI**, **SQLAlchemy** and **SQLite**.
Every request is authenticated with a JWT (HS256), and each user can only ever see and
change their own notes.

## Run locally

Requires Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Interactive docs (Swagger): http://localhost:8000/docs. Click **Authorize** and paste a token (without `Bearer `).

The SQLite database is created automatically as `notes.db` on first start.

### Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `JWT_SECRET` | `tech-interview-secret-2026` | HMAC secret used to verify and sign tokens |
| `DATABASE_URL` | `sqlite:///./notes.db` | SQLAlchemy database URL |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Lifetime of tokens issued by `/auth/login` |

The server reads these once at startup, so restart it after changing them.

## Run with Docker

```bash
docker compose up --build
```

Notes are stored in the `notes-data` volume and survive container restarts.

## Run the tests

```bash
pytest -q
```

Each test uses its own in-memory database, so the tests never touch `notes.db`.

## API

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/notes` | yes | Create a note `{title, content}` → 201 |
| `GET` | `/notes` | yes | List the caller's notes (newest first) |
| `GET` | `/notes/{id}` | yes | Get one of the caller's notes |
| `PUT` | `/notes/{id}` | yes | Replace title and content |
| `DELETE` | `/notes/{id}` | yes | Delete a note → 204 |
| `POST` | `/auth/signup` | no | Register `{email, password}` → 201 |
| `POST` | `/auth/login` | no | Get a token for a registered user |
| `GET` | `/auth/me` | yes | Show the user id the token belongs to |
| `GET` | `/health` | no | Liveness check |

Status codes: `401` for a missing, invalid or expired token; `404` for a note that
doesn't exist **or belongs to another user**; `409` for an email that's already
registered; `422` for invalid input.

## Example requests

```bash
ALICE='eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTEiLCJlbWFpbCI6ImFsaWNlQGV4YW1wbGUuY29tIn0.q3-bOsvHTjPq0CtuJ174WbKuIecGsTrYTU4BXzEC-F8'
BOB='eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTIiLCJlbWFpbCI6ImJvYkBleGFtcGxlLmNvbSJ9.o96fkJzsbiF1YB7WZOCQPooDq3eVYenHTKaJaBneiII'
```

Create, list, update and delete a note as Alice:

```bash
curl -s -X POST localhost:8000/notes \
  -H "Authorization: Bearer $ALICE" -H "Content-Type: application/json" \
  -d '{"title":"Shopping","content":"Milk, eggs"}'

curl -s localhost:8000/notes -H "Authorization: Bearer $ALICE"

curl -s -X PUT localhost:8000/notes/1 \
  -H "Authorization: Bearer $ALICE" -H "Content-Type: application/json" \
  -d '{"title":"Groceries","content":"Milk, eggs, bread"}'

curl -s -i -X DELETE localhost:8000/notes/1 -H "Authorization: Bearer $ALICE"
```

Bob can't see or touch Alice's notes:

```bash
curl -s localhost:8000/notes -H "Authorization: Bearer $BOB"
curl -s -i localhost:8000/notes/1 -H "Authorization: Bearer $BOB"
```

The first returns `[]`; the second returns `404`.

Sign up and log in as a new user:

```bash
curl -s -X POST localhost:8000/auth/signup -H "Content-Type: application/json" \
  -d '{"email":"carol@example.com","password":"correct-horse"}'

curl -s -X POST localhost:8000/auth/login -H "Content-Type: application/json" \
  -d '{"email":"carol@example.com","password":"correct-horse"}'
```

Use the returned `access_token` like the tokens above.

## Project structure

```
app/
├── main.py           # creates the app, registers routers, creates tables on startup
├── config.py         # settings from environment variables
├── auth.py           # verifies the Bearer token and returns the user id (sub)
├── security.py       # password hashing (argon2) and token issuing
├── database.py       # engine and one DB session per request
├── models.py         # database tables: User, Note
├── schemas.py        # request/response shapes (Pydantic)
└── routers/
    ├── notes.py      # notes CRUD
    └── auth.py       # signup, login, me
tests/test_notes.py
```

A request to `GET /notes/5` goes: router → `get_current_user_id` verifies the token
and returns `sub` → `get_db` opens a session → the query filters on
`id = 5 AND owner_id = sub` → the result is converted to `NoteRead` → the session is closed.

## Design decisions

- **Data isolation in the query.** Every read, update and delete goes through
  `get_owned_note`, which puts `owner_id = <token sub>` in the SQL `WHERE` clause.
  There is no way to load another user's note and forget to check it.
- **404 instead of 403** for another user's note, so the API doesn't reveal which note ids exist.
- **The owner comes from the token, never from the request body.** The input schemas
  have no `owner_id` field, so a client can't set it.
- **Pinned algorithm.** Tokens are verified with `algorithms=["HS256"]` only, which
  rejects `alg: none` and algorithm-switching attacks.
- **Signup and login.** Passwords are hashed with argon2. Login returns the same 401 for
  an unknown email and a wrong password, and does the same amount of hashing work in both
  cases, so it doesn't reveal which emails are registered. Email uniqueness is enforced by
  a database constraint, which is also safe when two signups happen at the same time.
- **Separate models and schemas.** `models.py` is what's stored; `schemas.py` is what the
  API accepts and returns. The password hash and `owner_id` are never returned.

## Known limitations and next steps

- The provided tokens have no `exp`, so expiry is checked when present but not required.
  In production every token should expire.
- In production, tokens would come from an identity provider (e.g. Keycloak, Auth0,
  AWS Cognito) and the secret from a secret manager. The provided secret is shorter than
  the 32 bytes recommended for HS256.
- Tables are created with `create_all` on startup; schema changes would need Alembic migrations.
- No pagination on `GET /notes`, no rate limiting on `/auth/login`, and no `PATCH` for partial updates.
- SQLite doesn't keep timezone information, so timestamps are returned without an offset (they are UTC).