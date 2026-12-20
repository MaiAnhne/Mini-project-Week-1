# Auth API Demo — Fullstack FastAPI + Next.js 15 + Docker DevOps

Hệ thống Authentication & User Management đầy đủ gồm **FastAPI Backend**, **Next.js 15 Frontend (SSR + CSR)**, **MySQL / MongoDB / Redis**, **Nginx Reverse Proxy (HTTP 80 & HTTPS 443)** và **CI/CD GitHub Actions**.

## Tổng quan kiến trúc hệ thống

```text
Browser / Client
       │  (Port 80 HTTP / Port 443 HTTPS)
       ▼
┌────────────────────────────────────────────────────────┐
│               Nginx Reverse Proxy (auth_nginx)         │
│   /      ──► frontend:3000 (Next.js 15 SSR + CSR)      │
│   /api/  ──► backend:8000  (FastAPI + Gunicorn/Uvicorn)│
└──────────────┬─────────────────────────┬───────────────┘
               │                         │
               ▼ (app_network)           ▼ (app_network)
     ┌──────────────────┐      ┌─────────────────────────┐
     │ Next.js 15 (SSR) │─────►│ FastAPI Backend         │
     │ INTERNAL_API_URL │      │ /ping, /health/services │
     └──────────────────┘      └────┬───────┬───────┬────┘
                                    │       │       │
                    ┌───────────────┘       │       └──────────────┐
                    ▼                       ▼                      ▼
           MySQL 8.0 (:3306)        MongoDB 7 (:27017)      Redis 7 (:6379)
         (volume: mysql_data)     (volume: mongo_data)    (volume: redis_data)
```

## Cấu trúc thư mục dự án

```text
auth_api_demo/
├── main.py                      # FastAPI app, logging, CORS, exception handlers, /ping, /health/services
├── gunicorn.conf.py             # Gunicorn UvicornWorker + rotating access/error logs
├── routers/                     # /register, /login, /token/refresh, /logout, /users/*
├── schemas/                     # Pydantic schemas
├── models/                      # SQLAlchemy User & RevokedToken (SQLite local / MySQL Docker)
├── utils/                       # JWT handler, bcrypt hashing, DB/Redis/MongoDB health checks
├── tests/test_api.py            # Automated pytest suite
├── Dockerfile                   # First FastAPI Dockerfile (Buổi 1)
├── Dockerfile.dev               # Backend dev image (uvicorn --reload)
├── Dockerfile.prod              # Backend prod multi-stage image (non-root + Gunicorn)
├── frontend/                    # Next.js 15 App Router (SSR + CSR)
│   ├── Dockerfile.dev           # Frontend dev image (next dev)
│   ├── Dockerfile.prod          # Frontend prod 3-stage standalone image
│   └── src/
├── database/                    # init.sql, backup.ps1, restore.ps1
├── nginx/                       # Reverse proxy config (HTTP 80 + SSL/TLS 443)
├── scripts/                     # push_dockerhub.ps1, monitor.ps1
├── .github/workflows/ci-cd.yml  # GitHub Actions CI/CD Basic
├── docker-compose.yml           # Full stack Development (1 command)
├── docker-compose.prod.yml      # Full stack Production (1 command)
├── render.yaml                  # Render Blueprint deployment
└── docs/                        # Tài liệu chi tiết từ Buổi 1 -> Buổi 8
```

## Hướng dẫn chạy nhanh (1 lệnh Docker Compose)

### 1. Chạy toàn bộ hệ thống (Development)

```powershell
# Tạo .env từ mẫu (nếu chưa có)
Copy-Item .env.example .env -ErrorAction SilentlyContinue

# Khởi chạy toàn bộ stack: MySQL + MongoDB + Redis + Backend + Frontend + Nginx
docker compose up --build
```

Truy cập qua **1 cổng duy nhất** (Nginx):
- Frontend (Next.js 15): `http://localhost/` và `https://localhost/`
- Backend API qua Proxy: `http://localhost/api/ping`
- Swagger UI: `http://localhost/api/docs`
- Services Health (SQL + Redis + MongoDB): `http://localhost/api/health/services`

### 2. Chạy Production Stack

```powershell
Copy-Item .env.prod.example .env.prod
# Cập nhật SECRET_KEY và passwords trong .env.prod
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

### 3. Backup, Restore & Monitoring

```powershell
# Giám sát container, healthcheck & logs
.\scripts\monitor.ps1

# Backup / Restore MySQL, MongoDB, Redis
.\database\backup.ps1
.\database\restore.ps1 -BackupFolder .\database\backups\<timestamp>
```

### 4. Chạy Local Không Cần Docker (Backend & Frontend)

```powershell
# Backend tests
.\.venv\Scripts\python.exe -m pytest -v

# Frontend production build
cd frontend
npm install
npm run build
```
