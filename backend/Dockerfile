FROM python:3.13.5-slim

WORKDIR /app

COPY requirements.lock ./requirements.lock
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock
# Python 3.13 removed stdlib audioop. Keep its pinned compatibility package
# installed even if the checked-in lockfile has not yet been regenerated.
RUN python -m pip install --no-cache-dir --no-deps audioop-lts==0.3.1

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"]
