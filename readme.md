**# Secure Notes API

A multi-user note-taking REST API built with **FastAPI**, **SQLAlchemy** and **SQLite**.
Every request is authenticated with a JWT (HS256), and each user can only ever see and
change their own notes.

## Quick start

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

Settings are read once at startup, so restart the server after changing them.

## Run with Docker

```bash
docker compose up --build
```

Or without Compose:

```bash
docker build -t secure-notes .
docker run --rm -p 8000:8000 -v notes-data:/data secure-notes
```

Notes are stored in the `notes-data` volume and survive container restarts. The container
runs as a non-root user.

## Run the tests

```bash
pytest -q                        # all tests
pytest -q tests/test_auth.py     # token verification, signup, login
pytest -q tests/test_notes.py    # CRUD, data isolation, validation
```

Each test gets its own in-memory database (via FastAPI's `dependency_overrides`), so tests
never touch `notes.db` and can't affect each other.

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
├── main.py                  # creates the app, registers routers, creates tables on startup
├── core/
│   ├── config.py            # settings from environment variables
│   └── security.py          # JWT verify/issue, password hashing (argon2)
├── db/
│   └── session.py           # engine, Base, one DB session per request
├── models/                  # database tables (what is stored)
│   ├── note.py
│   └── user.py
├── schemas/                 # request/response shapes (what the API accepts and returns)
│   ├── note.py
│   └── auth.py
├── repositories/            # all database queries
│   ├── note_repository.py
│   └── user_repository.py
└── api/
    ├── deps.py              # dependencies: current user, DB session
    └── routes/
        ├── notes.py
        └── auth.py
tests/
├── conftest.py              # client fixture with an isolated in-memory DB
├── helpers.py               # test tokens and helper functions
├── test_auth.py
└── test_notes.py
```

### How a request flows

`GET /notes/5` with a Bearer token:

1. **`api/routes/notes.py`** matches the route. FastAPI resolves its dependencies first.
2. **`api/deps.py`** extracts the token from the `Authorization` header and verifies it
   (signature, algorithm, expiry) via `core/security.py`, returning the user id (`sub`).
   An invalid token stops the request here with `401`.
3. **`db/session.py`** opens a database session for this request.
4. **`repositories/note_repository.py`** runs `SELECT ... WHERE id = 5 AND owner_id = <sub>`.
5. If nothing is found, the route returns `404`; otherwise the note is converted to the
   `NoteRead` schema and returned as JSON.
6. The session is closed, even if an error occurred.

## Design decisions

- **Data isolation is enforced by the repository layer.** Every `NoteRepository` method
  takes an `owner_id`, and the ownership check is part of the SQL `WHERE` clause. There is
  no method that loads a note without an owner, so a route can't forget the check.
- **Routes are thin.** They handle HTTP only (status codes, errors); queries live in
  repositories, which keeps each part small and easy to change.
- **No separate service layer.** There is no business logic beyond data access yet, so a
  service layer would only pass calls through. It would be the next step once rules grow
  (for example sharing notes between users).
- **404 instead of 403** for another user's note, so the API doesn't reveal which note ids exist.
- **The owner comes from the token, never from the request body.** The input schemas have
  no `owner_id` field, so a client can't set it.
- **Pinned algorithm.** Tokens are verified with `algorithms=["HS256"]` only, which rejects
  `alg: none` and algorithm-switching attacks.
- **Signup and login.** Passwords are hashed with argon2. Login returns the same 401 for an
  unknown email and a wrong password, and does the same hashing work in both cases, so it
  doesn't reveal which emails are registered. Email uniqueness is enforced by a database
  constraint, which is also safe when two signups happen at the same time.
- **Models and schemas are separate.** Models describe what's stored; schemas describe what
  the API accepts and returns. The password hash and `owner_id` are never returned.

## AI usage and verification

I used AI assistants to generate boilerplate and first drafts, then verified the result by
running it, writing tests, and reading the code. Problems I found and fixed:

| Problem | How it showed up | Cause and fix |
|---|---|---|
| Valid tokens rejected with 401 | Every request failed although the token decoded fine on its own | An old server process was still running with a previously configured secret; settings are read only at startup. Killed the stale process and restarted. |
| Token creation crashed (`'int' object has no attribute 'utc'`) | Signup/login returned 500 | An auto-import brought in `timezone` from the `time` module (an integer) instead of `datetime.timezone`. Fixed the import. |
| Duplicate signup returned 500 | Signing up twice with the same email | The database's unique-constraint error wasn't handled. Now caught and returned as `409 Conflict`. |
| `DATABASE_URL` silently ignored | The app worked locally but couldn't create its database inside Docker | The settings field was named `database_uri`, so the `DATABASE_URL` environment variable never matched it. Renamed the field. |
| Signup returned 500 for a new user | The route returned a token, but was declared to return a user | Separated responsibilities: signup returns the user, login issues the token. |

Each fix is covered by a test where possible (for example
`test_duplicate_email_is_rejected` and the token-attack tests in `test_auth.py`).

## Known limitations and next steps

- The provided tokens have no `exp`, so expiry is checked when present but not required.
  In production every token should expire.
- In production, tokens would come from an identity provider (e.g. Keycloak, Auth0,
  AWS Cognito) and the secret from a secret manager. The provided secret is shorter than
  the 32 bytes recommended for HS256.
- Tables are created with `create_all` on startup; schema changes would need Alembic migrations.
- No pagination on `GET /notes`, no rate limiting on `/auth/login`, and no `PATCH` for partial updates.
- SQLite doesn't keep timezone information, so timestamps are returned without an offset (they are UTC).**