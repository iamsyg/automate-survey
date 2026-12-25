# Stage 1.1 — Implementation Workflow

## Feature: Project Setup and Application Foundation

---

### Full Stack — Docker Compose

1. Run `docker compose up --build` from the project root.
2. Compose builds the backend with Python 3.13.5 and the frontend with Node 22.17.1.
3. Compose starts PostgreSQL 16.16 and waits for its health check to pass.
4. Compose starts FastAPI with `DATABASE_URL` pointed at the `db` service.
5. Compose starts Vite with `VITE_API_BASE_URL` set to `http://localhost:8000`.
6. Open the frontend at `http://localhost:5173`.

---

### Backend Health Check

**API:** `GET /api/health`

1. Request arrives at FastAPI.
2. FastAPI resolves the `get_db` dependency — creates a `SessionLocal` instance using the lazily-initialised SQLAlchemy engine.
3. `health_check` handler calls `db.execute(text("SELECT 1"))` to verify the database connection.
4. Returns `{"status": "ok", "database": "connected"}` with HTTP 200.
5. `get_db` closes the session in its `finally` block.

---

### Error Handling

1. Any `HTTPException` (e.g. 404) is caught by `http_exception_handler` and returns `{"error": "<detail>"}`.
2. Any `RequestValidationError` returns `{"error": "Validation error", "details": [...]}` with HTTP 422.
3. Any unhandled `Exception` returns `{"error": "Internal server error"}` with HTTP 500.

---

### Configuration Loading

1. On first import of `app.core.config`, Pydantic Settings reads `DATABASE_URL` and `FRONTEND_ORIGIN` from the `.env` file (or environment variables).
2. The `settings` singleton is used by `database.py` and `main.py`.

---

### Database Session

1. `get_engine()` creates the SQLAlchemy engine on first call using `settings.DATABASE_URL`.
2. `get_session_local()` creates the `sessionmaker` bound to that engine on first call.
3. `get_db()` yields a session per request and closes it afterwards.

---

### Frontend — Application Start

1. `main.tsx` renders `<App>` wrapped in `<BrowserRouter>` and `<StrictMode>`.
2. `App.tsx` defines routes inside `<AppLayout>`:
   - `/` → `Dashboard`
   - `/surveys`, `/respondents`, `/calls`, `/review` → `Placeholder`

---

### Frontend — AppLayout (`AppLayout.tsx`)

1. Renders a fixed sidebar with `NavLink` items for each route.
2. Active route is highlighted via Tailwind classes.
3. Renders a top header bar.
4. Renders `<Outlet>` as the main content area for the active route.

---

### Frontend — Dashboard (`Dashboard.tsx`)

1. On mount, calls `api.get("/api/health")` using the Axios instance from `services/api.ts`.
2. `services/api.ts` uses `VITE_API_BASE_URL` env variable (defaults to `http://localhost:8000`).
3. On success: displays "Connected" in green.
4. On failure: displays "Unreachable" in red.
5. While pending: displays "Checking…".
