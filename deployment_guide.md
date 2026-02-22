# NuxBill Deployment Guide v2.0

> [!IMPORTANT]
> This guide covers deploying the **FastAPI + Flask Hybrid** architecture.
> Before deploying, set `ALLOWED_HOSTS` and `CORS_ORIGINS` in your `.env` file with your real domain.

---

## Architecture Overview

NuxBill runs as **three services**:

| Service | Process | Purpose |
|---------|---------|---------|
| **Web Server** | Gunicorn + UvicornWorker | Serves FastAPI (async API) + Flask (admin panel) |
| **Background Worker** | ARQ | Disconnects expired users, runs scheduled tasks |
| **Redis** | redis-server | Message broker for ARQ worker |

**Entry point**: `app.asgi:fastapi_app`
**Worker entry**: `app.worker.WorkerSettings`
**Database driver**: `asyncmy` (async MySQL for SQLAlchemy 2.0)

---

# Part A — Ubuntu Server Deployment

## 1. System Packages

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y \
    python3 python3-pip python3-venv python3-dev \
    nginx mysql-server redis-server git \
    libmysqlclient-dev build-essential

# FreeRADIUS (required for hotspot auth)
sudo apt install -y freeradius freeradius-mysql freeradius-utils
```

## 2. Database Setup (MySQL)

```bash
sudo mysql -u root -p
```

```sql
CREATE DATABASE phpnuxbill CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'nuxbill'@'localhost' IDENTIFIED BY 'StrongPassword123!';
GRANT ALL PRIVILEGES ON phpnuxbill.* TO 'nuxbill'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

## 3. FreeRADIUS Configuration

### Enable SQL Module
```bash
cd /etc/freeradius/3.0/mods-enabled
sudo ln -s ../mods-available/sql sql
```

### Configure Database Connection
Edit `/etc/freeradius/3.0/mods-available/sql`:
```ini
driver = "rlm_sql_mysql"
dialect = "mysql"
server = "localhost"
port = 3306
login = "nuxbill"
password = "StrongPassword123!"
radius_db = "phpnuxbill"
```

### Enable SQL in Sites
Edit `/etc/freeradius/3.0/sites-available/default`:
- Uncomment `sql` in `authorize`, `accounting`, `session`, and `post-auth` sections.

### Allow Router Access
Edit `/etc/freeradius/3.0/clients.conf`:
```ini
client 192.168.88.0/24 {
    secret = testing123
    shortname = mikrotik-subnet
}
```

### Restart FreeRADIUS
```bash
sudo systemctl restart freeradius
sudo systemctl enable freeradius
```

## 4. Application Setup

```bash
# Clone project
sudo mkdir -p /var/www/nuxbill
sudo chown www-data:www-data /var/www/nuxbill
cd /var/www/nuxbill
git clone <your-repo-url> .

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
```

### Environment Configuration
```bash
cp .env.example .env
nano .env
```

Set these values in `.env`:
```env
FLASK_ENV=production
SECRET_KEY=<generate-a-64-char-random-string>
JWT_SECRET_KEY=<generate-a-different-64-char-string>

# Database
DB_HOST=localhost
DB_PORT=3306
DB_NAME=phpnuxbill
DB_USER=nuxbill
DB_PASS=StrongPassword123!

# Encryption (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
FERNET_KEY=<generated-fernet-key>

# Redis (for background worker)
REDIS_URL=redis://localhost:6379

# Security — MUST set for production
ALLOWED_HOSTS=wifi.example.com,api.example.com
CORS_ORIGINS=https://wifi.example.com
SESSION_COOKIE_SECURE=1

# M-PESA (Safaricom)
MPESA_CONSUMER_KEY=<your-key>
MPESA_CONSUMER_SECRET=<your-secret>
MPESA_SHORTCODE=174379
MPESA_PASSKEY=<your-passkey>
MPESA_CALLBACK_BASE_URL=https://wifi.example.com
MPESA_ENV=sandbox
```

> **Generate secrets quickly:**
> ```bash
> python3 -c "import secrets; print(secrets.token_hex(32))"  # SECRET_KEY / JWT_SECRET_KEY
> python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # FERNET_KEY
> ```

### Initialize Database
```bash
python3 init_system.py

# Run database migrations
alembic upgrade head
```

## 5. Systemd Services

### A. Web Server — `nuxbill.service`
```bash
sudo nano /etc/systemd/system/nuxbill.service
```

```ini
[Unit]
Description=NuxBill Web Server (Gunicorn + Uvicorn)
After=network.target mysql.service redis-server.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/nuxbill
Environment="PATH=/var/www/nuxbill/venv/bin"
EnvironmentFile=/var/www/nuxbill/.env
ExecStart=/var/www/nuxbill/venv/bin/gunicorn \
    -k uvicorn.workers.UvicornWorker \
    --workers 3 \
    --bind unix:/var/www/nuxbill/nuxbill.sock \
    --access-logfile /var/log/nuxbill/access.log \
    --error-logfile /var/log/nuxbill/error.log \
    --timeout 120 \
    app.asgi:fastapi_app
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### B. Background Worker — `nuxbill-worker.service`
```bash
sudo nano /etc/systemd/system/nuxbill-worker.service
```

```ini
[Unit]
Description=NuxBill Background Worker (ARQ)
After=network.target redis-server.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/nuxbill
Environment="PATH=/var/www/nuxbill/venv/bin"
EnvironmentFile=/var/www/nuxbill/.env
ExecStart=/var/www/nuxbill/venv/bin/arq app.worker.WorkerSettings
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Create Log Directory & Start Services
```bash
sudo mkdir -p /var/log/nuxbill
sudo chown www-data:www-data /var/log/nuxbill

sudo systemctl daemon-reload
sudo systemctl enable redis-server nuxbill nuxbill-worker
sudo systemctl start redis-server nuxbill nuxbill-worker
```

### Verify Services
```bash
sudo systemctl status nuxbill
sudo systemctl status nuxbill-worker
sudo systemctl status redis-server
```

## 6. Nginx Configuration

```bash
sudo nano /etc/nginx/sites-available/nuxbill
```

```nginx
server {
    listen 80;
    server_name wifi.example.com;

    client_max_body_size 10M;

    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # API & App (FastAPI + Flask)
    location / {
        include proxy_params;
        proxy_pass http://unix:/var/www/nuxbill/nuxbill.sock;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120;
    }

    # Static files (served directly by Nginx)
    location /static {
        alias /var/www/nuxbill/app/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # Prometheus metrics (restrict to internal)
    location /metrics {
        include proxy_params;
        proxy_pass http://unix:/var/www/nuxbill/nuxbill.sock;
        allow 127.0.0.1;
        deny all;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/nuxbill /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
```

## 7. SSL Certificate (HTTPS)

**Required** for M-PESA callbacks and secure cookies.

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d wifi.example.com
```

## 8. Firewall

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

## 9. Verify Deployment

```bash
# Health check
curl https://wifi.example.com/api/health

# API docs
# Visit: https://wifi.example.com/api/docs

# Logs
sudo journalctl -u nuxbill -f
sudo journalctl -u nuxbill-worker -f
```

---

# Part B — Docker Deployment

## 1. Project Structure

Create these files in your project root:

### `Dockerfile`

```dockerfile
FROM python:3.13-slim

# System deps for MySQL client
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libmariadb-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy application
COPY . .

# Create non-root user
RUN useradd -m nuxbill && chown -R nuxbill:nuxbill /app
USER nuxbill

EXPOSE 5000

CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", \
     "--workers", "3", "--bind", "0.0.0.0:5000", \
     "--access-logfile", "-", "--error-logfile", "-", \
     "--timeout", "120", "app.asgi:fastapi_app"]
```

### `docker-compose.yml`

```yaml
version: "3.8"

services:
  # --- Database ---
  db:
    image: mysql:8.0
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: ${DB_ROOT_PASS:-rootpass}
      MYSQL_DATABASE: ${DB_NAME:-phpnuxbill}
      MYSQL_USER: ${DB_USER:-nuxbill}
      MYSQL_PASSWORD: ${DB_PASS:-StrongPassword123!}
    volumes:
      - mysql_data:/var/lib/mysql
    ports:
      - "3306:3306"
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 10s
      timeout: 5s
      retries: 5

  # --- Redis ---
  redis:
    image: redis:7-alpine
    restart: always
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # --- Web Server (FastAPI + Flask) ---
  web:
    build: .
    restart: always
    ports:
      - "5000:5000"
    env_file: .env
    environment:
      DB_HOST: db
      DB_PORT: "3306"
      REDIS_URL: redis://redis:6379
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./logs:/app/logs

  # --- Background Worker ---
  worker:
    build: .
    restart: always
    command: ["arq", "app.worker.WorkerSettings"]
    env_file: .env
    environment:
      DB_HOST: db
      DB_PORT: "3306"
      REDIS_URL: redis://redis:6379
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  # --- Nginx Reverse Proxy ---
  nginx:
    image: nginx:alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./app/static:/var/www/static:ro
      - certbot_certs:/etc/letsencrypt:ro
    depends_on:
      - web

volumes:
  mysql_data:
  redis_data:
  certbot_certs:
```

### `nginx.conf` (for Docker)

```nginx
upstream nuxbill_app {
    server web:5000;
}

server {
    listen 80;
    server_name wifi.example.com;

    client_max_body_size 10M;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;

    location / {
        proxy_pass http://nuxbill_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120;
    }

    location /static {
        alias /var/www/static;
        expires 30d;
    }

    location /metrics {
        proxy_pass http://nuxbill_app;
        allow 172.16.0.0/12;
        deny all;
    }
}
```

### `.dockerignore`

```
venv/
__pycache__/
*.pyc
.env
.git/
logs/
debug_db.txt
*.sock
```

## 2. Docker Environment Setup

Create `.env` in the project root:

```env
FLASK_ENV=production
SECRET_KEY=<generate-a-64-char-random-string>
JWT_SECRET_KEY=<generate-a-different-64-char-string>

DB_NAME=phpnuxbill
DB_USER=nuxbill
DB_PASS=StrongPassword123!
DB_ROOT_PASS=rootpass

# Encryption
FERNET_KEY=<generated-fernet-key>

# Security
ALLOWED_HOSTS=wifi.example.com
CORS_ORIGINS=https://wifi.example.com
SESSION_COOKIE_SECURE=1

# M-PESA (Safaricom)
MPESA_CONSUMER_KEY=<your-key>
MPESA_CONSUMER_SECRET=<your-secret>
MPESA_SHORTCODE=174379
MPESA_PASSKEY=<your-passkey>
MPESA_CALLBACK_BASE_URL=https://wifi.example.com
MPESA_ENV=sandbox
```

> [!CAUTION]
> Never commit `.env` to version control. Add it to `.gitignore`.

## 3. Running with Docker

```bash
# Build and start all services
docker compose up -d --build

# Check status
docker compose ps

# View logs
docker compose logs -f web
docker compose logs -f worker

# Initialize database (first run only)
docker compose exec web python init_system.py

# Stop everything
docker compose down

# Stop and remove data (DESTRUCTIVE)
docker compose down -v
```

## 4. SSL with Docker

Use Certbot standalone or a companion container:

```bash
# On the host machine (stop nginx container first)
docker compose stop nginx
sudo certbot certonly --standalone -d wifi.example.com
docker compose start nginx
```

Or use the `nginx-proxy` + `acme-companion` approach for automatic renewal.

---

# Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` inside venv/container |
| `ValueError: too many values to unpack` | Ensure `asyncmy` is installed (not `aiomysql`) |
| `Could not parse SQLAlchemy URL` | Check `.env` — `DB_HOST` should be a hostname, not a full URL |
| Worker not processing tasks | Verify Redis is running: `redis-cli ping` |
| 502 Bad Gateway | Check socket permissions: `ls -la /var/www/nuxbill/nuxbill.sock` |
| M-PESA callbacks fail | Ensure HTTPS is active and `MPESA_CALLBACK_BASE_URL` is correct |
| Static files 404 | Verify Nginx `alias` path matches your project layout |
