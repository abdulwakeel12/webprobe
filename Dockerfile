
FROM python:3.11.9-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN python -m playwright install --with-deps chromium \
    && chmod -R a+rX /ms-playwright

RUN useradd --create-home worker

COPY backend/ ./backend/
COPY alembic/ ./alembic/
COPY alembic.ini .

USER worker

CMD ["python", "-m", "celery", "-A", "backend.app.celery_app:celery_app", "worker", "--loglevel=INFO", "--concurrency=1"]
