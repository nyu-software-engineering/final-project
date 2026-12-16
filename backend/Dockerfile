# Backend sessions API. Build from the repository root with:
#   docker build -t <dockerhub-user>/backend backend
# Configure with MONGO_URI and MONGO_DB_NAME. DigitalOcean sets PORT.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first so code changes reuse this layer.
COPY requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

# The code uses relative imports, so it must stay a package named backend.
COPY . backend/

RUN useradd --create-home --uid 10001 appuser
USER appuser

ENV HOST=0.0.0.0 \
    PORT=5001
EXPOSE 5001

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request as r; r.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT', '5001'), timeout=4)"

# Flask development server until the team approves a WSGI server.
CMD ["python", "-m", "backend.app"]
