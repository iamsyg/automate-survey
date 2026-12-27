# AI Survey Platform

An AI-powered, multilingual voice survey platform.

## Run the full stack with Docker

Install Docker Desktop, then run this from the project root:

```bash
docker compose up --build
```

This starts PostgreSQL, runs the tracked Alembic migrations, and then starts the
FastAPI backend and Vite frontend. All published ports bind to `127.0.0.1`, so
the development services are only reachable from this computer. The API has no
authentication and is intended for local development only.

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- Database-backed health check: http://localhost:8000/api/health

Press `Ctrl+C` to stop the services. To remove the containers while preserving
the database volume, run:

```bash
docker compose down
```

To also delete the database data, run `docker compose down -v`.

View combined service logs with:

```bash
docker compose logs -f
```

The Docker base images and Python dependency lockfile are pinned so
collaborators use the same runtime and dependency versions. The source
directories are mounted into the app containers, so backend and frontend code
changes reload during development.

The backend lockfile is generated from `backend/requirements.txt` using uv.
To regenerate it after changing direct dependencies, install uv 0.8.23 and run
these commands from `backend/`:

```bash
python -m pip install uv==0.8.23
python -m uv pip compile --universal --generate-hashes --python-version 3.13 --output-file requirements.lock requirements.txt
```

## Run backend tests locally

```bash
cd backend
python -m pip install --require-hashes -r requirements.lock
pytest tests/
```

## Environment variables

Compose supplies the connection and API URLs for the full-stack setup. For
running services outside Docker, the examples are in `backend/.env.example` and
`frontend/.env.example`. To enable Twilio, set `TWILIO_ACCOUNT_SID`,
`TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`, and `TWILIO_NGROK_URL` in
`backend/.env`; the public HTTPS URL must route to the backend on port 8000.
Twilio trial accounts can call only verified destination numbers. The respondent
page's test-call action requires the operator to confirm respondent consent.
