# Buổi 3: Docker Frontend (Next.js 15)

## 1. Kiến trúc SSR + CSR trong Next.js 15 Container

- **SSR (`src/app/page.tsx`)**: Server Component chạy bên trong container `frontend`, gọi tới Backend FastAPI qua DNS nội bộ của Docker Compose: `INTERNAL_API_URL=http://backend:8000/ping`.
- **CSR (`src/components/AuthClientPanel.tsx`)**: Client Component chạy trên trình duyệt người dùng, gọi API qua `NEXT_PUBLIC_API_URL` (`http://localhost:8000` ở dev hoặc `/api` khi qua Nginx ở Buổi 5).

## 2. So sánh `Dockerfile.dev` vs `Dockerfile.prod` (Next.js 15)

| Tiêu chí | `frontend/Dockerfile.dev` | `frontend/Dockerfile.prod` |
|---|---|---|
| Lệnh chạy | `npm run dev` (`next dev`) | `next build` -> `node server.js` (`output: "standalone"`) |
| Stages | 1 stage | 3 stages (`deps` -> `builder` -> `runner`) |
| Hot Reload | Có (mount `./frontend:/app`, giữ `/app/node_modules` anonymous volume) | Không (build tĩnh immutable) |
| Bảo mật | User mặc định | Non-root user `nextjs` (UID 1001) |

## 3. Lệnh thực hành Buổi 3

```powershell
# Cài dependencies & test build production Next.js 15 cục bộ
cd frontend
npm install
npm run build
cd ..

# Build & chạy Frontend + Backend kết nối qua network nội bộ app_network
docker compose up --build

# Build riêng image production Frontend
docker build -f frontend/Dockerfile.prod -t auth-api-frontend:prod ./frontend
```
