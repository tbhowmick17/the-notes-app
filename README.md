# Secure Notes API

A multi-user notes REST API built with FastAPI, SQLAlchemy and SQLite, secured with JWT (HS256).

## Run locally

Requires Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs (click **Authorize** and paste a token without `Bearer `)

The SQLite database `notes.db` is created automatically on first start.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `JWT_SECRET` | `tech-interview-secret-2026` | Secret used to sign and verify tokens |
| `DATABASE_URL` | `sqlite:///./notes.db` | SQLAlchemy database URL |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Lifetime of tokens issued by `/auth/login` |

Restart the server after changing them.

## Run with Docker

```bash
docker compose up --build
```

Notes are stored in the `notes-data` volume and survive restarts.

## Run the tests

```bash
pytest -q
```

Tests use an in-memory database and never touch `notes.db`.

## Try it

```bash
curl -s -X POST localhost:8000/auth/signup -H "Content-Type: application/json" \
  -d '{"email":"carol@example.com","password":"correct-horse"}'

TOKEN=$(curl -s -X POST localhost:8000/auth/login -H "Content-Type: application/json" \
  -d '{"email":"carol@example.com","password":"correct-horse"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')

curl -s -X POST localhost:8000/notes -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"title":"Shopping","content":"Milk, eggs"}'

curl -s localhost:8000/notes -H "Authorization: Bearer $TOKEN"
```
