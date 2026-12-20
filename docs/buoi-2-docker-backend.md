# Buổi 2: Docker Backend (FastAPI)

## 1. So sánh môi trường Dev vs Prod

| Tiêu chí | Development (`Dockerfile.dev`) | Production (`Dockerfile.prod`) |
|---|---|---|
| Process Manager | `uvicorn main:app --reload` | `gunicorn main:app -c gunicorn.conf.py` (`UvicornWorker`) |
| Multi-worker | 1 process (hỗ trợ hot-reload) | Nhiều worker (`GUNICORN_WORKERS`, mặc định 2-4) |
| Source Code | Mount volume từ host (`-v ${PWD}:/app`) | Copy trực tiếp vào image (immutable) |
| Tối ưu Image | Single-stage đơn giản | Multi-stage (`builder` + `runtime`), non-root `appuser` |
| Cấu hình bí mật | File `.env` (gitignored), mẫu `.env.example` | Inject biến môi trường khi deploy / `--env-file` |

## 2. Cấu hình `.env` cho Backend

- `models/user_model.py` đọc theo thứ tự ưu tiên: `DATABASE_URL` -> `DB_URI` -> `DB_URL` -> mặc định `sqlite:///./auth_api.db`.
- `utils/jwt_handler.py` đọc `SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` qua `python-dotenv`.

## 3. Lệnh thực hành Buổi 2

### Chạy Dev Mode (Mount volume để auto-reload)
```powershell
# Build image dev
docker build -f Dockerfile.dev -t auth-api-backend:dev .

# Chạy container dev, mount thư mục hiện tại vào /app và nạp .env
docker run -d --name auth-api-dev `
  -p 8000:8000 `
  --env-file .env `
  -v ${PWD}:/app `
  auth-api-backend:dev

# Xem log reload trực tiếp
docker logs -f auth-api-dev
```

### Chạy Production Mode (Multi-stage + Gunicorn workers)
```powershell
# Build image production
docker build -f Dockerfile.prod -t auth-api-backend:prod .

# Kiểm tra dung lượng image (mục tiêu < 400MB)
docker images auth-api-backend:prod

# Chạy container production
docker run -d --name auth-api-prod `
  -p 8000:8000 `
  --env-file .env `
  auth-api-backend:prod
```
