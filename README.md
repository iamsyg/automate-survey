# AI Survey Platform

An AI-powered, multilingual voice survey platform.

## Run the full stack with Docker

Install Docker Desktop, then run this from the project root:

```bash
docker compose up --build
```

This starts PostgreSQL, the FastAPI backend, and the Vite frontend together.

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

The Docker base images and Python requirements are pinned so collaborators use
the same runtime versions. The source directories are mounted into the app
containers, so backend and frontend code changes reload during development.

## Run backend tests locally

```bash
cd backend
pytest tests/
```

## Environment variables

Compose supplies the connection and API URLs for the full-stack setup. For
running services outside Docker, the examples are in `backend/.env.example` and
`frontend/.env.example`.
