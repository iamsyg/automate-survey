# AI Survey Platform

An AI-powered, multilingual voice survey platform.

---

## Local Development

### Prerequisites

- Docker Desktop
- Python 3.11+
- Node.js 20+

---

### 1. Start PostgreSQL

```bash
docker compose up -d
```

---

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env if needed

uvicorn app.main:app --reload
```

Backend runs at: http://localhost:8000
Health check: http://localhost:8000/api/health

---

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Frontend runs at: http://localhost:5173

---

### 4. Run Backend Tests

```bash
cd backend
pytest tests/
```

---

## Environment Variables

### Backend (`backend/.env`)

| Variable         | Description                        | Default                                                   |
|------------------|------------------------------------|-----------------------------------------------------------|
| DATABASE_URL     | PostgreSQL connection string       | postgresql://survey_user:survey_pass@localhost:5432/survey_db |
| FRONTEND_ORIGIN  | Allowed CORS origin                | http://localhost:5173                                     |

### Frontend (`frontend/.env`)

| Variable            | Description          | Default                  |
|---------------------|----------------------|--------------------------|
| VITE_API_BASE_URL   | Backend API base URL | http://localhost:8000    |
