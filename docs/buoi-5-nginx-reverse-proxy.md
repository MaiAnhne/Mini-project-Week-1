# Buổi 5: Nginx Reverse Proxy

## 1. Cơ chế `upstream` và `proxy_pass`

- **`upstream`**: khai báo nhóm server đích nội bộ theo tên service Docker (`backend:8000`, `frontend:3000`), hỗ trợ load balancing và tách cấu hình server khỏi `location`.
- **`proxy_pass http://backend_upstream/;`** (có dấu `/` ở cuối): Nginx cắt bỏ prefix `/api/` trước khi chuyển tiếp sang FastAPI (VD: `GET /api/ping` → `GET /ping` tại `backend:8000`).
- **`proxy_pass http://frontend_upstream;`** (không cắt prefix): toàn bộ route `/` được chuyển sang Next.js 15, kèm header `Upgrade` / `Connection` cho WebSocket HMR.

## 2. Routing qua 1 cổng duy nhất (Port 80 & 443)

- `http://localhost/` & `https://localhost/` → Next.js 15 Frontend (`frontend:3000`)
- `http://localhost/api/ping` & `https://localhost/api/ping` → FastAPI Backend (`backend:8000/ping`)
- `http://localhost/api/docs` → FastAPI Swagger UI (nhờ `ROOT_PATH=/api` + `X-Forwarded-Prefix: /api`)
- `http://localhost/nginx-health` → trả về `200 healthy`

## 3. SSL/TLS (Port 443)

- [nginx/entrypoint.sh](file:///d:/auth_api_demo/nginx/entrypoint.sh) tự sinh self-signed certificate (`/etc/nginx/certs/server.crt` & `server.key`) khi chưa mount cert thật, giúp test `https://localhost` ngay trên local. Khi deploy production với domain thật, chỉ cần mount cert Let's Encrypt vào `/etc/nginx/certs/`.
