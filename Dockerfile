# Backend FastAPI para Google Cloud Run
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=America/Mexico_City

# Cloud Run usa hora UTC; el sistema guarda y calcula fechas en hora de Mexico
# (saludo, "hoy es...", estado del dia y la hora de cada registro)
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# primero las dependencias, para que Docker las reutilice si solo cambia el codigo
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY backend/ .

# Cloud Run indica el puerto en la variable PORT
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}
