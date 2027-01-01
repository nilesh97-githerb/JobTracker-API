# JobTracker API

A practical **software engineering portfolio project** for tracking job and internship applications. The first release includes a REST API, SQL database, responsive local dashboard, input validation, migrations, and automated tests. It is a single-user learning/demo app, not a production SaaS service.

## Features

- Create, view, update, archive, and restore applications.
- Track status, company, role, URL, application date, deadline, follow-up date, and notes.
- Search by company or role, filter by status, and paginate results.
- Avoid accidental duplicate company/role combinations (case and whitespace normalized).
- Show active applications, interviews, offers, and follow-ups due. Archived and closed applications are excluded from due counts.
- Interactive OpenAPI documentation and a simple dashboard at `/`.

## Stack

Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic, pytest. SQLite is the default local database; PostgreSQL can be configured using `DATABASE_URL`. The automated tests in this repository use SQLite; PostgreSQL wiring is provided but has not been integration-tested against a live PostgreSQL instance.

## Run locally

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000/** for the dashboard and **http://127.0.0.1:8000/docs** for Swagger UI. Use fictional sample data. If you skip migrations on a brand-new local database, the server creates the initial tables, but use the migration command first for version-tracked database development.

### Optional PostgreSQL development setup

With Docker Compose available, set `POSTGRES_PASSWORD` to a strong local development password, start `docker compose up -d db`, and set `DATABASE_URL` to `postgresql+psycopg://jobtracker:<url-encoded-password>@127.0.0.1:5432/jobtracker`. Run `python -m alembic upgrade head` before starting the server. Do not commit passwords, connection strings containing credentials, or data files.

## API quick reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check application availability |
| POST | `/applications` | Create (201; 409 for duplicate) |
| GET | `/applications?search=backend&status=applied&limit=20&offset=0` | Filter and paginate active applications |
| GET | `/applications/{id}` | View an application |
| PATCH | `/applications/{id}` | Update specific fields |
| POST | `/applications/{id}/archive` | Archive without deleting |
| POST | `/applications/{id}/restore` | Restore archived item |
| GET | `/summary` | Counts by status and due follow-ups |

Create a fictional record using Swagger or curl:

```bash
curl -X POST http://127.0.0.1:8000/applications \
  -H 'Content-Type: application/json' \
  -d '{"company":"Example Labs","role":"Backend Intern","status":"applied","source_url":"https://example.com/jobs"}'
```

Allowed statuses: `saved`, `applied`, `interview`, `offer`, `rejected`, `withdrawn`.

## Architecture

```text
Dashboard / Swagger UI
        |
    FastAPI routes  -- Pydantic validation
        |
    SQLAlchemy session/model
        |
    SQLite (local) or PostgreSQL (optional)
```

The model keeps display text and normalized lookup keys separately. A database uniqueness constraint prevents duplicate applications even if two requests arrive together. PATCH updates only submitted fields; the archive flag preserves history without permanent deletion. Filtering uses SQLAlchemy's parameter binding; the dashboard renders user text via `textContent` rather than inserting raw HTML.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The tests cover creation, retrieval, validation, duplicate conflicts, updates, archive/restore, filters, pagination, analytics, and persistence across server restarts. A manually triggered GitHub Actions workflow is included; local tests were run and passed. Tests run against temporary SQLite files and contain fictional examples only.

## Security and portfolio notes

Run this unauthenticated demo on localhost only. Before any public deployment or multi-user use, add authentication, per-user authorization, rate limits, deployment configuration, and further security testing. Do not include real recruiting records, credentials, or personal information in the repository. The dashboard is not a substitute for a production job application system.

## Next milestones

- [x] Initial model, REST endpoints, validation and pagination
- [x] Archive/restore and summary dashboard
- [x] SQLite integration tests and initial Alembic migration
- [ ] Verify integration with a live PostgreSQL database
- [ ] Authentication and multi-user authorization
- [ ] Record a demo and review before public release

This initial version was developed with AI assistance as a learning and portfolio project; practice explaining, testing and modifying the code independently before presenting it in an interview.

Local validation: 16 tests passed on Python 3.12 (SQLite); the dashboard JavaScript passed Node syntax checking.
