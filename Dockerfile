# ---------- Base image ----------
FROM python:3.12-slim AS base

# Prevents Python from buffering stdout/stderr (better container logs)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# ---------- Install dependencies first (layer caching) ----------
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---------- Copy application code ----------
COPY app/ .

# Run as a non-root user (security best practice)
RUN useradd -m appuser && chown -R appuser /app
USER appuser

EXPOSE 5000

# Basic container-level health check (also hit by Nginx / ECS / EC2 monitors)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

# gunicorn = production-grade WSGI server (Flask dev server is not for prod)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
