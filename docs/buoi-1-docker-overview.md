# Buổi 1: Tổng quan Docker & Containerization

## 1. Khái niệm cốt lõi

- **Docker**: Nền tảng đóng gói và chạy ứng dụng trong môi trường cô lập (container), đảm bảo chạy đồng nhất giữa máy dev và server production.
- **Image**: Bản mẫu chỉ đọc (read-only template) chứa OS tối giản, runtime (Python/Node), thư viện và source code. Được build từ `Dockerfile`.
- **Container**: Thực thể đang chạy (running instance) được tạo ra từ một Image. Có thể start, stop, restart, hoặc xóa mà không làm thay đổi Image gốc.
- **Volume**: Cơ chế lưu trữ dữ liệu bền vững (persistent storage) nằm ngoài vòng đời container, dùng để lưu dữ liệu database (MySQL, MongoDB, Redis) hoặc logs khi container bị xóa/tạo lại.
- **Network**: Mạng ảo nội bộ do Docker quản lý giúp các container giao tiếp với nhau bằng **tên service / tên container** (ví dụ `backend:8000`, `mysql:3306`, `redis:6379`) thay vì IP cứng.

## 2. Phân biệt `Dockerfile` và `docker-compose.yml`

| Tiêu chí | `Dockerfile` | `docker-compose.yml` |
|---|---|---|
| Mục đích | Định nghĩa cách **build 1 Image** (từng bước cài đặt) | Định nghĩa & điều phối **nhiều Container** chạy cùng nhau |
| Phạm vi | 1 service đơn lẻ (VD: chỉ Backend hoặc chỉ Frontend) | Toàn bộ stack (FE + BE + DB + Nginx Proxy) |
| Thành phần chính | `FROM`, `WORKDIR`, `COPY`, `RUN`, `EXPOSE`, `CMD` | `services`, `ports`, `volumes`, `networks`, `depends_on`, `env_file` |
| Lệnh thường dùng | `docker build`, `docker run` | `docker compose up -d`, `docker compose down` |

## 3. Cấu trúc thư mục dự án (FE, BE, DB, Proxy)

```text
auth_api_demo/
├── main.py                  # Backend FastAPI entrypoint
├── routers/                 # Auth & Users API routes
├── schemas/                 # Pydantic request/response schemas
├── models/                  # SQLAlchemy models & DB session
├── utils/                   # JWT handler & password hashing
├── tests/                   # Automated pytest suite
├── requirements.txt         # Python dependencies
├── Dockerfile               # Dockerfile đầu tiên cho Backend FastAPI
├── .dockerignore            # Loại bỏ .venv, .git, logs, *.db khỏi build context
├── frontend/                # Next.js 15 Frontend (triển khai ở Buổi 3)
├── database/                # Cấu hình & backup/restore DB (triển khai ở Buổi 4)
├── nginx/                   # Cấu hình Reverse Proxy (triển khai ở Buổi 5)
└── docs/                    # Tài liệu từng buổi
```

## 4. Lệnh Docker CLI thực hành Buổi 1

```bash
# Build image đầu tiên cho FastAPI backend
docker build -t auth-api-backend:v1 .

# Kiểm tra danh sách images
docker images

# Chạy container từ image vừa build (map port 8000 máy host -> 8000 container)
docker run -d --name auth-api -p 8000:8000 --env-file .env.example auth-api-backend:v1

# Kiểm tra container đang chạy & xem logs
docker ps
docker logs -f auth-api

# Test endpoint /ping
curl http://localhost:8000/ping

# Dừng và xóa container khi xong
docker stop auth-api
docker rm auth-api
```
