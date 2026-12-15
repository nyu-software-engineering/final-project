FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY arena ./arena

RUN useradd --no-create-home --shell /usr/sbin/nologin arena
USER arena

CMD ["python", "-m", "arena.worker"]
