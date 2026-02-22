FROM python:3.13-slim

# System deps for MySQL client
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libmariadb-dev pkg-config curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy application
COPY . .

# Create non-root user
RUN useradd -m nuxbill && chown -R nuxbill:nuxbill /app
USER nuxbill

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:5000/api/health || exit 1

CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", \
     "--workers", "3", "--bind", "0.0.0.0:5000", \
     "--access-logfile", "-", "--error-logfile", "-", \
     "--timeout", "120", "app.asgi:fastapi_app"]
