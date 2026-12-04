FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for psycopg2 and scientific packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY smarthome/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY smarthome/ .

EXPOSE 8001

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8001"]
