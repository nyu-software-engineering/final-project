FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt gunicorn==27.0.1

COPY *.py sample_places.json ./web_app/
COPY static/ ./web_app/static/
COPY templates/ ./web_app/templates/

USER 10001:10001
EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "web_app.app:create_app()"]
