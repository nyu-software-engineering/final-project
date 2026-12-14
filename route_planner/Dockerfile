FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt gunicorn==27.0.1

COPY *.py ./route_planner/

USER 10001:10001
EXPOSE 5001

CMD ["gunicorn", "--bind", "0.0.0.0:5001", "route_planner.app:app"]
