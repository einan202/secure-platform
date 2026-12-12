FROM python:3.13-slim AS base
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --system app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app app

FROM base AS test
COPY backend/requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY backend/tests tests
COPY backend/pytest.ini .
COPY data /data
CMD ["pytest", "-v", "-p", "no:cacheprovider"]

FROM base AS runtime
COPY data /data
USER app
EXPOSE 3001
CMD ["sh", "-c", "python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 3001 --no-server-header --no-access-log --forwarded-allow-ips='*'"]
