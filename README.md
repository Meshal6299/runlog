# Runlog

A small full-stack running journal. Register, log your runs (date, distance, time, type, notes), and search them by notes, run type and distance. Every user only ever sees their own runs.

<!-- TODO: add a screenshot or short GIF of the app here, e.g. docs/screenshot.png -->
<!-- ![Runlog screenshot](docs/screenshot.png) -->

**Stack:** Python 3.14, FastAPI, SQLite, plain HTML/JavaScript frontend, Docker Compose, pytest, ruff, GitHub Actions.

## Run it

You need [Docker](https://docs.docker.com/get-docker/) with Compose.

```bash
git clone https://github.com/YOUR-USERNAME/runlog.git
cd runlog
cp .env.example .env
# open .env and set SECRET_KEY to a long random value, for example:
#   python -c "import secrets; print(secrets.token_hex(32))"
docker compose up --build
```

Open <http://localhost:8000>, register, log in and add a run. 

The database lives in a Docker volume (`runlog-data`), so your data survives restarts. `docker compose down -v` deletes it.

### Run without Docker (development)

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run uvicorn runlog.main:app --reload --env-file .env
```

### Tests and linting

```bash
uv run pytest
uv run ruff check .
```

CI runs both on every push.

## How it works

```
Browser (HTML + JS)
      |  fetch() with  Authorization: Bearer <token>
      v
FastAPI app  ── routers: users (register, login), runs (CRUD + search)
      |            auth: Argon2 password hashing, JWT tokens
      v
SQLite file  (runlog.db, stored on a Docker volume)
```

FastAPI also serves the frontend (`src/runlog/static/index.html`), so the page and the API share one address and no CORS setup is needed.

```
src/runlog/
├── main.py          # creates the app, plugs in routers, serves the frontend
├── database.py      # get_connection() and init_db()
├── schema.sql       # tables, created on startup if missing
├── schemas.py       # Pydantic request models and validation rules
├── auth.py          # password hashing and the current-user dependency
├── routers/
│   ├── users.py     # POST /register, POST /login
│   └── runs.py      # GET, POST, PUT, DELETE /runs
└── static/index.html
tests/               # pytest suite (temporary database per test)
```

### API

| Method | Path | Auth | What it does |
|---|---|---|---|
| POST | `/register` | no | Create a user (email + password, 8+ characters) |
| POST | `/login` | no | Returns a JWT access token |
| GET | `/runs` | yes | List your runs; filters: `q`, `run_type`, `min_km`, `max_km` |
| POST | `/runs` | yes | Add a run |
| PUT | `/runs/{id}` | yes | Replace one of your runs |
| DELETE | `/runs/{id}` | yes | Delete one of your runs |
| GET | `/health` | no | Health check |

Run types: `long`, `easy`, `recovery`, `interval`, `tempo`, `threshold`, `race`. Anything else is rejected with a 422.

## Design decisions

- **Passwords are hashed with Argon2** (`pwdlib`). The database never holds a real password, and login always answers "Invalid email or password" whether the email or the password was wrong, so it can't be used to discover which emails exist.
- **JWT access tokens** (PyJWT, HS256, 30-minute expiry). The server stores no sessions; the signed token carries the user id. The signing key comes from the `SECRET_KEY` environment variable and is read when needed, so a missing key fails loudly instead of signing with nothing.
- **Ownership is enforced in the SQL itself.** Updates and deletes use `where id = ? and user_id = ?`, and listing uses `where user_id = ?`. Someone else's run answers 404, the same as a run that doesn't exist, so run ids can't be probed.
- **Validate at the edge.** Pydantic models reject bad input before any handler runs: distance and duration must be greater than 0, dates must be real dates, and the run type must be one of the seven allowed values. Emails are lowercased so `A@b.com` and `a@b.com` are the same user.
- **SQL always uses `?` placeholders.** User input is never pasted into a query string. The search builds its `where` clause from fixed condition strings and passes only the values as parameters.
- **Foreign keys are switched on for every connection** (`PRAGMA foreign_keys = ON`), because SQLite ignores them by default.
- **The schema is part of the package** and runs with `create table if not exists` on startup, so a fresh container creates its own tables.
- **Tests never touch real data.** A fixture points the app at a temporary database for each test and builds the tables from the same schema file. Important rules are tested from both sides: a request that should succeed, and one that must be refused (no token, bad token, other user's data).
- **User text is rendered with `textContent`**, never `innerHTML`, to avoid script injection through notes.

## Results

<!-- TODO: fill these in after running:  uv add --dev pytest-cov  &&  uv run pytest --cov=runlog -->

- Tests: **TODO passing** (`uv run pytest`)
- Coverage: **TODO %** (`uv run pytest --cov=runlog`)
- CI: ruff + pytest on every push (badge above)

## Limitations

- SQLite is a single-file database, so this is built for one server, not horizontal scaling.
- No password reset, email verification or rate limiting on login.
- The token is kept in the browser's `localStorage`, which is simple but readable by any script on the page. A production app would use an HTTP-only cookie.
- Tokens cannot be revoked; they simply expire after 30 minutes.
- The `tags` tables exist in the schema but are not used by the API or the UI yet.
- Not deployed; it runs locally and in Docker. Hosting is planned for a later project.
