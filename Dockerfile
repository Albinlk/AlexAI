FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    JARVIS_HOST=0.0.0.0

WORKDIR /app

# This project uses only Python's standard library; no dependency install is needed.
COPY server.py build.py ./
COPY viewer ./viewer
COPY notes ./notes

RUN python build.py \
    && useradd --create-home --uid 10001 app \
    && mkdir -p /app/builds /app/notes/captures \
    && chown -R app:app /app

USER app

EXPOSE 4700

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os; from urllib.request import urlopen; port = os.environ.get('PORT', '4700'); urlopen(f'http://127.0.0.1:{port}/healthz', timeout=3)" || exit 1

CMD ["python", "server.py"]
