# Buổi 7: Giám sát & Logging

## 1. Lệnh Docker CLI giám sát & debug thực tế

```powershell
# Xem danh sách container, trạng thái (healthy / unhealthy) và port
docker ps

# Xem logs realtime của từng service
docker logs -f auth_nginx
docker logs -f auth_backend
docker logs -f auth_frontend

# Truy cập shell bên trong container để debug mạng / DNS / file log
docker exec -it auth_backend sh
docker exec -it auth_nginx sh
docker exec -it auth_frontend sh

# Kiểm tra chi tiết healthcheck của một container
docker inspect --format "{{json .State.Health}}" auth_backend
```

## 2. Cơ chế ghi Log của Nginx & Gunicorn

- **Nginx** ([nginx/default.conf](file:///d:/auth_api_demo/nginx/default.conf)): sử dụng `log_format detailed_proxy` ghi lại `$remote_addr`, `$request`, `$status`, `$request_time`, `$upstream_response_time`, `$upstream_addr` đồng thời ra `/dev/stdout` / `/dev/stderr` và file `./logs/nginx/proxy_access.log`, `./logs/nginx/proxy_error.log`.
- **Gunicorn** ([gunicorn.conf.py](file:///d:/auth_api_demo/gunicorn.conf.py)): sử dụng `logconfig_dict` ghi access log (`gunicorn_access.log`) và error log (`gunicorn_error.log`) ra cả `stdout`/`stderr` (cho `docker logs`) và rotating files trong `logs/`.
- **FastAPI App** ([main.py](file:///d:/auth_api_demo/main.py)): middleware gán `X-Request-ID` & `X-Process-Time-Ms` và ghi log vào `logs/app.log`.

## 3. Xử lý lỗi mạng & CORS thường gặp khi qua Reverse Proxy

1. **`502 Bad Gateway` từ Nginx**: thường do `upstream` trỏ tới `localhost` thay vì tên service Docker (`backend:8000`, `frontend:3000`) hoặc container backend chưa pass `healthcheck`.
2. **Lỗi CORS khi gọi API từ trình duyệt**:
   - Khi FE và BE cùng đi qua Nginx trên 1 origin (`http://localhost` và `http://localhost/api/...`), request là **same-origin** nên không bị trình duyệt chặn CORS.
   - Nếu truy cập chéo origin (VD: FE ở `:3000` gọi BE ở `:8000`), cần khai báo đúng domain trong `CORS_ALLOW_ORIGINS` (không dùng `*` nếu bật `allow_credentials=True`).
3. **Swagger UI (`/api/docs`) không load được `openapi.json`**: do Nginx strip `/api/` khi proxy. Đã xử lý bằng `ROOT_PATH=/api` trong [main.py](file:///d:/auth_api_demo/main.py) và header `X-Forwarded-Prefix: /api`.
