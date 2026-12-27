# Buổi 4: Docker Database Services (MySQL, MongoDB, Redis)

Xem [luồng sản phẩm và cách kiểm thử](t2-sieu-thi.md) để kiểm tra dữ liệu thật sau khi các dịch vụ báo healthy.

## 1. Các dịch vụ Database & Volume Persist

| Service | Container Name | Image | Port | Named Volume | Mục đích |
|---|---|---|---|---|---|
| `mysql` | `auth_mysql` | `mysql:8.0` | `3306` | `mysql_data:/var/lib/mysql` | Lưu Users & RevokedTokens |
| `mongodb` | `auth_mongodb` | `mongo:7` | `27017` | `mongo_data:/data/db` | Bản sao sản phẩm, sync_logs, sync_locks |
| `redis` | `auth_redis` | `redis:7-alpine` | `6379` | `redis_data:/data` | Danh sách sản phẩm và trạng thái JWT |

## 2. Kết nối từ Backend qua Container Name

Trong mạng nội bộ `app_network`, `backend` kết nối các database qua tên service/container (không dùng `localhost`):
- `DATABASE_URL=mysql+pymysql://auth_user:auth_password@mysql:3306/auth_api_db`
- `REDIS_URL=redis://redis:6379/0`
- `MONGO_URI=mongodb://root:rootpassword@mongodb:27017/?authSource=admin`

Kiểm tra nhanh từ Backend:
```powershell
curl http://localhost:8000/health/services
```

## 3. Backup & Restore Data Container

- **Backup toàn bộ MySQL + MongoDB + Redis**:
  ```powershell
  .\database\backup.ps1
  ```
- **Restore từ thư mục backup**:
  ```powershell
  .\database\restore.ps1 -BackupFolder .\database\backups\<timestamp>
  ```
