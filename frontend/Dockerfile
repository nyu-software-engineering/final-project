# Frontend web pages. Build from the repository root with:
#   docker build -t <dockerhub-user>/frontend frontend
# DigitalOcean sets PORT.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first so code changes reuse this layer.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

RUN useradd --create-home --uid 10001 appuser
USER appuser

ENV PORT=5000
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request as r; r.urlopen('http://127.0.0.1:%s/' % os.environ.get('PORT', '5000'), timeout=4)"

# Flask development server until the team approves a WSGI server.
CMD ["sh", "-c", "exec flask --app app run --host 0.0.0.0 --port \"${PORT:-5000}\""]
