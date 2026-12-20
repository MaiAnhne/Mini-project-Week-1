# Buổi 6: Triển khai Production (Docker Hub, Render, Railway, AWS EC2)

## 1. So sánh nền tảng triển khai

| Nền tảng | Mô hình | Phù hợp với |
|---|---|---|
| **Render** | PaaS từ Git/Dockerfile (`render.yaml`) | Demo nhanh FE + BE tách service, có free tier + HTTPS sẵn |
| **Railway** | PaaS hỗ trợ Dockerfile & Docker Compose + Managed MySQL/Mongo/Redis | Fullstack nhanh gọn, ít cấu hình hạ tầng |
| **AWS EC2** | VPS Linux tự chủ hoàn toàn với `docker-compose.prod.yml` | Mô hình thực tế **FE + BE + DB + Nginx Proxy** trên 1 stack, tùy biến SSL/TLS |

## 2. Đẩy Production Images lên Docker Hub

```powershell
# Đăng nhập Docker Hub
docker login

# Build & Push cả 3 images (Backend, Frontend, Nginx)
.\scripts\push_dockerhub.ps1 -DockerHubUsername <your_username> -Tag v1.0.0
```

## 3. Deploy toàn bộ stack lên AWS EC2 với `docker-compose.prod.yml`

1. Cài Docker Engine & Docker Compose plugin trên Ubuntu EC2, mở Security Group port **22, 80, 443**.
2. Copy `docker-compose.prod.yml`, `database/init.sql`, và tạo `.env.prod` từ [.env.prod.example](file:///d:/auth_api_demo/.env.prod.example) (thay `SECRET_KEY`, password DB, `DOCKERHUB_USERNAME`).
3. Kéo image và khởi chạy toàn bộ stack:
   ```bash
   docker compose -f docker-compose.prod.yml --env-file .env.prod pull
   docker compose -f docker-compose.prod.yml --env-file .env.prod up -d
   ```
4. **SSL/TLS thật (HTTPS) với Certbot**: cấp chứng chỉ Let's Encrypt cho domain và copy `fullchain.pem` / `privkey.pem` vào volume `nginx_certs` dưới tên `server.crt` và `server.key`, sau đó `docker compose -f docker-compose.prod.yml restart nginx`.

## 4. Deploy nhanh lên Render / Railway

- **Render**: Push repo lên GitHub → chọn **New Blueprint** → Render tự đọc [render.yaml](file:///d:/auth_api_demo/render.yaml) để deploy `auth-api-backend` và `auth-api-frontend` có sẵn HTTPS public URL.
- **Railway**: Kết nối repo GitHub → thêm service từ `Dockerfile.prod` (BE), `frontend/Dockerfile.prod` (FE) và plugin MySQL/MongoDB/Redis → gán biến môi trường qua Railway Variables.
