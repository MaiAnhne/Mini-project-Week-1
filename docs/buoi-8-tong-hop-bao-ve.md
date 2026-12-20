# Buổi 8: Tổng hợp & Bảo vệ Mini Project

## 1. Pipeline Build & Khởi chạy toàn hệ thống (1 lệnh)

```powershell
docker compose up --build
```

Thứ tự khởi động tự động nhờ `healthcheck` + `depends_on`:
1. **Database Layer** (`mysql`, `mongodb`, `redis`): khởi tạo volume persistent (`mysql_data`, `mongo_data`, `redis_data`) và vượt qua `healthcheck`.
2. **Backend Layer** (`backend`): kết nối tới `mysql:3306`, `mongodb:27017`, `redis:6379` qua DNS nội bộ `app_network`, seed tài khoản admin mặc định, pass `/ping` healthcheck.
3. **Frontend Layer** (`frontend`): khởi động Next.js 15, Server Component (`SSR`) gọi `http://backend:8000/ping` qua `INTERNAL_API_URL`, pass healthcheck port `3000`.
4. **Reverse Proxy Layer** (`nginx`): sinh SSL cert (nếu chưa mount), mở port `80` & `443`, route `/` → `frontend:3000` và `/api/` → `backend:8000`.

## 2. Giải thích kiến trúc & tối ưu hiệu năng (Bảo vệ bài làm)

- **Dev vs Prod**:
  - Dev (`docker-compose.yml`): mount source code để hot-reload (`uvicorn --reload`, `next dev`), dễ debug.
  - Prod (`docker-compose.prod.yml`): multi-stage builds (`Dockerfile.prod` cho BE dùng Gunicorn multi-worker; `frontend/Dockerfile.prod` dùng Next.js `output: "standalone"`), chạy non-root user (`appuser`, `nextjs`), immutable container, chỉ mở port `80`/`443`.
- **Tối ưu dung lượng Image (< 400MB)**:
  - Dùng base image gọn (`python:3.12-slim`, `node:22-alpine`, `nginx:1.27-alpine`).
  - Loại bỏ file thừa khỏi context bằng `.dockerignore` (`.venv`, `node_modules`, `.next`, `logs`, `*.db`).
  - Tách stage `builder`/`deps` khỏi stage `runtime`/`runner` để không mang build tools & cache vào image cuối.
- **Bảo mật `.env` & HTTPS**:
  - Không commit `.env`, `.env.prod` (đã đưa vào `.gitignore` và `.dockerignore`), chỉ commit `.env.example` và `.env.prod.example`.
  - Hỗ trợ HTTPS port `443` với self-signed cert ở local và Certbot/Let's Encrypt trên server thật.

## 3. Đối chiếu toàn bộ Tiêu chí Đánh giá

| Nhóm tiêu chí | Trạng thái & File minh chứng |
|---|---|
| 1. Docker Backend (FastAPI) | `Dockerfile.dev`, `Dockerfile.prod`, `gunicorn.conf.py`, `.env.example` |
| 2. Docker Frontend (Next.js 15) | `frontend/Dockerfile.dev`, `frontend/Dockerfile.prod`, `next.config.ts` (`standalone`), SSR + CSR |
| 3. Docker Compose tổng thể | `docker-compose.yml` & `docker-compose.prod.yml` kết nối qua `app_network` |
| 4. Docker Database Services | MySQL, MongoDB, Redis với named volumes, healthcheck, `backup.ps1` / `restore.ps1` |
| 5. Nginx Reverse Proxy | `nginx/default.conf`, `nginx/snippets/proxy_routes.conf`, `nginx/Dockerfile` (80 & 443) |
| 6. Triển khai Production | `scripts/push_dockerhub.ps1`, `render.yaml`, `docker-compose.prod.yml`, `docs/buoi-6-production-deploy.md` |
| 7. Bảo vệ bài làm & CI/CD | `.github/workflows/ci-cd.yml`, `scripts/monitor.ps1`, `README.md`, `docs/buoi-8-tong-hop-bao-ve.md` |
| Bonus (Multi-stage, `.env` an toàn, HTTPS) | Đều đã cấu hình đầy đủ trong `Dockerfile.prod`, `.gitignore`/`.dockerignore`, `nginx/default.conf` |
