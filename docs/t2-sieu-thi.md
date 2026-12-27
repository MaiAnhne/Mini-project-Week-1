# Quản lý sản phẩm siêu thị

## Chạy thử

Giao diện quản lý nằm tại [Chợ Xanh](http://localhost/). Đăng nhập bằng tài khoản admin đã cấu hình để thêm danh mục và sản phẩm đầu tiên. Giao diện dùng `GET /categories` để hiển thị tên danh mục. Trang [demo xác thực](http://localhost/demo) vẫn hỗ trợ đăng ký và kiểm tra phiên.

Tạo `.env` từ `.env.example` nếu chưa có. Đặt `SECRET_KEY`, `DEFAULT_ADMIN_PASSWORD` và mật khẩu database riêng. Admin chỉ được tạo khi chưa tồn tại. Khởi động bằng `docker compose up -d --build`. Xem `/api/health/services` qua Nginx.

Đăng nhập bằng `POST /api/login` với username và password. Gửi `Authorization: Bearer <access_token>` cho các lệnh sau. Trong Swagger, dùng đường dẫn không có tiền tố `/api`.

1. Với admin, gọi `POST /categories` bằng `{"name":"Đồ uống","slug":"do-uong"}`. Dùng id trả về thay cho 1 trong ví dụ.
2. Gửi `POST /products` với JSON bên dưới. SKU và slug phải duy nhất.
3. Gọi `GET /products` hai lần. Kiểm tra header `X-Cache` và thời hạn bằng `docker compose exec redis redis-cli TTL products:list`.
4. Dùng `PUT /products/{id}` với toàn bộ JSON đã thay đổi stock. Trường tùy chọn bị bỏ qua sẽ về giá trị mặc định. Gọi lại danh sách để thấy MISS và giá trị mới.
5. Chạy đồng bộ thủ công, gọi `DELETE /products/{id}`, đồng bộ lần nữa rồi kiểm tra số bản ghi đã xóa trong `sync_logs`.

```json
{
  "sku": "MILK-001", "name": "Sữa tươi", "slug": "sua-tuoi",
  "price": "32000.00", "cost_price": "25000.00", "category_id": 1,
  "stock": 40, "attributes": {"size": "1L"}, "status": "active"
}
```

Giá có tối đa hai chữ số thập phân. Giá và tồn kho phải không âm. Trạng thái nhận active, inactive hoặc archived. API này phục vụ quản lý kho, người có quyền đọc thấy cả giá vốn và các trạng thái.

## Phân quyền và phiên

`users.role → roles.name` gán một vai trò cho mỗi tài khoản. Bảng nối `role_permissions` có khóa chính ghép và liên kết nhiều-nhiều với `permissions`. Admin đổi vai trò bằng `PATCH /users/{id}/role` với `{"role":"staff"}`. Quyền được tra từ SQL mỗi lần gọi, kể cả khi danh sách đã có trong Redis.

| Vai trò | Mã quyền sản phẩm |
| --- | --- |
| user (mặc định khi đăng ký), customer | product.read |
| staff | product.read, product.create, product.update |
| admin | các quyền của staff và product.delete |

Tạo danh mục dùng product.create. Token thiếu hoặc bị thu hồi trả 401, thiếu quyền trả 403, sản phẩm không tồn tại trả 404, trùng SKU/slug trả 409, dữ liệu sai trả 422.

Redis lưu loại token và mã người dùng tại `jwt:<jti>` đến thời điểm exp. Khi logout, gửi kèm `refresh_token` để thu hồi cả cặp. Redis đánh dấu revoked, SQL lưu `revoked_tokens` và cập nhật `refresh_tokens.revoked`. API vẫn kiểm tra chữ ký, hạn và danh sách thu hồi SQL nếu Redis chưa ghi nhận thu hồi. Refresh yêu cầu bản ghi phiên tương ứng, nên người dùng có refresh token từ trước migration cần đăng nhập lại.

## Luồng dữ liệu

- MySQL là nguồn chính. GET danh sách đọc Redis trước. MISS truy vấn MySQL theo id rồi lưu JSON 30 giây. HIT dùng lại JSON. BYPASS đọc SQL khi chưa cấu hình Redis hoặc Redis lỗi.
- Sau commit thêm, sửa, xóa, backend tăng `products:list:version` và xóa `products:list`. Redis kiểm tra phiên bản bằng Lua trước khi ghi lại cache. Nếu Redis mất kết nối lúc ghi, cache cũ có thể tồn tại đến hết TTL. Ghi trực tiếp bằng SQL cũng bỏ qua invalidation.
- Khi có `MONGO_URI`, backend kiểm tra khi khởi động và mỗi 5 phút. Mỗi ngày UTC chạy đến khi có một lần thành công. Khóa `sync_locks` có hạn một giờ để nhiều worker tránh chạy đồng thời. Backend phải hoạt động để lịch chạy.
- PyMongo upsert toàn bộ sản phẩm theo id SQL, giữ giá dưới dạng Decimal128, thêm synced_at và sync_version. Sau khi ghi xong, job xóa bản sao thuộc phiên bản trước. Dành riêng collection `products` cho job này. Đây là bản sao hiện tại, không lưu lịch sử từng sản phẩm. `sync_logs` ghi phiên chạy, thời điểm, trạng thái, số dòng và số xóa hoặc loại lỗi khi MongoDB còn truy cập được.

```powershell
docker compose exec backend python -m utils.product_sync
docker compose exec backend python -c "import os,pymongo; db=pymongo.MongoClient(os.environ['MONGO_URI'])[os.getenv('MONGO_INITDB_DATABASE') or 'auth_logs']; print(list(db.sync_logs.find().sort('started_at',-1).limit(3)))"
docker compose logs backend | Select-String 'query_ms|cache=|Product sync'
```

## Migration và kiểm thử

Sau 0001 và 0002 của [buổi 1](t2-database.md), 0003 tạo bảng siêu thị, phiên và dữ liệu quyền. 0004 thêm image_url. 0005 đổi hashed_password thành password_hash, giới hạn email 100 ký tự, thêm khóa ngoại vai trò và chuyển ID người dùng cùng các khóa tham chiếu trên MySQL sang BIGINT UNSIGNED. Kiểm tra email dài và vai trò ngoài danh sách trước khi nâng cấp. Sao lưu trước khi đổi schema. Downgrade về 0002 xóa dữ liệu siêu thị, quyền và phiên.

```powershell
python -m pytest -q
docker compose exec backend alembic check
docker compose exec backend python -m scripts.benchmark_products
```

Benchmark dev yêu cầu DEFAULT_ADMIN_PASSWORD đúng với admin hiện tại và Redis riêng vì script xóa cache danh sách trước mỗi cặp. Dùng FastAPI TestClient, bao gồm xác thực, phân quyền và xử lý response. MISS bao gồm chi phí ghi cache. Log query_ms đo riêng câu SELECT sản phẩm.

| 100 sản phẩm, 20 cặp, MySQL 8.0 và Redis 7 | Trung vị |
| --- | ---: |
| MISS | 58,788 ms |
| HIT | 42,958 ms |

Trong lần đo này trung vị giảm 26,9%. Kết quả phụ thuộc máy và tải.

Để chạy tích hợp, dùng ba dịch vụ thử nghiệm **riêng và trống**. Đặt DATABASE_URL trỏ MySQL, REDIS_URL, MONGO_URI, SECRET_KEY, DEFAULT_ADMIN_PASSWORD trong môi trường shell. Đặt `$env:DISPOSABLE_TEST_DB='yes'` rồi chạy `python -m scripts.check_supermarket` từ thư mục gốc. Script tạo dữ liệu, chờ 31 giây để kiểm tra TTL, kiểm tra cache sau ghi, đồng bộ và xóa bản sao, kiểm tra logout. Dữ liệu thử còn lại sau khi chạy. Chỉ thử `alembic downgrade 0002`, `alembic upgrade head` và `alembic check` trên database tạm đã tách khỏi backend đang chạy.
