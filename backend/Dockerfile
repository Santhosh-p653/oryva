# Backend image. Build context is the repository root (the app reads content/curated/ at runtime).
#   docker build -f backend/Dockerfile .
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Layout mirrors the repository: config.py finds the root as parents[2] of backend/app/config.py.
WORKDIR /app/backend

COPY backend/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY backend/alembic.ini ./alembic.ini
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY content /app/content

# Non-root user. /data holds the SQLite file and is meant to be a mounted volume.
RUN useradd --system --uid 10001 --home-dir /app oryva \
    && mkdir /data \
    && chown oryva:oryva /data
USER oryva

ENV ORYVA_DATABASE_URL=sqlite:////data/oryva.db \
    ORYVA_AUDIO_CACHE_DIR=/data/audio_cache \
    ORYVA_COOKIE_SECURE=true
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

# Migrate, then serve. One process only: rate limits and Sarvam usage stats are in memory (docs/implementation-plan.md).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:get_app --factory --host 0.0.0.0 --port 8000"]
