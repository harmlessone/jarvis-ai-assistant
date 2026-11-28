FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system jarvis && adduser --system --ingroup jarvis jarvis

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=jarvis:jarvis . .

USER jarvis
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3)"

CMD ["gunicorn", "main:app", "--bind", "0.0.0.0:8000", "--workers", "2", "--worker-class", "uvicorn_worker.GunicornUVicornWorker", "--access-logfile", "-", "--error-logfile", "-"]
