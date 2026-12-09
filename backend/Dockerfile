FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

RUN useradd --create-home --uid 10001 plagix
USER plagix

EXPOSE 8000
# Single worker: the MVP job store is in-process memory (see IMPLEMENTATION_PLAN.md).
# --proxy-headers / --forwarded-allow-ips: trust X-Forwarded-For only from your reverse proxy / the Next.js server.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips=${FORWARDED_ALLOW_IPS:-127.0.0.1}"]
