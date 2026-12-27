# Thực hành SQL, SQLAlchemy, Alembic và MongoDB

## 1. Chạy môi trường học

Từ thư mục gốc, tạo file cấu hình nếu chưa có rồi chạy Docker Compose.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
docker compose ps
docker compose exec backend alembic current
```

Mở [Swagger](http://localhost/api/docs) và [trạng thái dịch vụ](http://localhost/api/health/services).
Kiểm tra từng mục trong `services`, đặc biệt là `database` và `mongodb`.
Trong mạng Compose, backend dùng PyMySQL kết nối tới `mysql:3306` qua `DATABASE_URL`.
Khi chạy trực tiếp trên Windows, dùng `127.0.0.1` và cổng MySQL đã công bố.
Nếu không cấu hình URL nào, ứng dụng dùng SQLite trong `auth_api.db`.

## 2. Từ đối tượng Python đến bảng SQL

SQL là ngôn ngữ truy vấn dữ liệu. Mỗi hàng trong bảng biểu diễn một bản ghi.
Trong `models/user_model.py`, lớp `Project` ánh xạ tới bảng `projects`.
`mapped_column` mô tả cột, còn `relationship` cho phép truy cập các đối tượng liên quan.

- **Một – nhiều**. Một người sở hữu nhiều dự án. Mỗi dự án có một khóa ngoại
  `projects.owner_id` tham chiếu khóa chính `users.id`.
- **Nhiều – nhiều**. Một người có thể tham gia nhiều dự án và mỗi dự án có nhiều thành viên.
  Bảng `project_members` dùng cặp `(project_id, user_id)` làm khóa chính để tránh trùng.
  Chủ dự án được xác định riêng qua `owner_id`.

## 3. Thử CRUD với hai tài khoản khác nhau

Đăng ký A và B bằng `POST /register`. Ghi lại ID của B. Đăng nhập A bằng
`POST /login`, sao chép `access_token` vào **Authorize** trong Swagger.

| Thao tác | API | SQL tương ứng |
| --- | --- | --- |
| Tạo dự án | POST /projects | INSERT |
| Xem danh sách | GET /projects | SELECT |
| Xem chi tiết | GET /projects/{project_id} | SELECT |
| Thay tên và danh sách thành viên | PUT /projects/{project_id} | UPDATE và cập nhật bảng liên kết |
| Xóa dự án | DELETE /projects/{project_id} | DELETE |

Dùng dữ liệu sau cho POST, thay 3 bằng ID thật của B.

```json
{"name": "Website thực tập", "member_ids": [3]}
```

Lấy `id` từ phản hồi 201. Đăng nhập B và đổi token trong Swagger.
B xem được dự án nhưng khi sửa hoặc xóa sẽ nhận 404. Đăng nhập lại A,
gửi PUT với `{"name":"Website mới","member_ids":[]}` để bỏ B.
B sẽ nhận 404 khi xem lại. PUT thay toàn bộ danh sách, bỏ qua `member_ids` cũng xóa hết thành viên.
Xóa tài khoản chủ sở hữu sẽ xóa cả các dự án người đó sở hữu.

Trước khi xóa dự án, mở MySQL để đối chiếu dữ liệu. Nhập mật khẩu khi được hỏi.

```powershell
docker compose exec mysql sh -c 'mysql -u "$MYSQL_USER" -p "$MYSQL_DATABASE"'
```

```sql
SELECT p.id, p.name, u.username AS owner, COUNT(pm.user_id) AS members
FROM projects AS p
JOIN users AS u ON u.id = p.owner_id
LEFT JOIN project_members AS pm ON pm.project_id = p.id
GROUP BY p.id, p.name, u.username;
```

`LEFT JOIN` giữ lại dự án có 0 thành viên. So sánh kết quả trước và sau PUT.

## 4. Quản lý phiên bản schema

Alembic lưu phiên bản hiện tại trong `alembic_version`. Phiên bản `0001` tạo
`users` và `revoked_tokens`. Với database cũ, migration kiểm tra tên cột của hai bảng
trước khi dùng lại. Cần kiểm tra riêng kiểu dữ liệu và ràng buộc nếu từng chỉnh bảng thủ công.
Phiên bản `0002` thêm hai bảng dự án. Các bản `0003–0005` bổ sung [sản phẩm, phân quyền và phiên đăng nhập](t2-sieu-thi.md). Backend tự nâng lên `head` khi khởi động.

```powershell
docker compose exec backend alembic history
docker compose exec backend alembic check
```

Sau khi sửa model, chạy `docker compose exec backend alembic revision --autogenerate -m "add project description"`.
Đọc cả `upgrade()` và `downgrade()` trong file mới, kiểm tra nguy cơ mất dữ liệu,
rồi chạy `docker compose exec backend alembic upgrade head`. Lưu model và file migration cùng commit Git.

**Chỉ thử downgrade trên database tạm**. Từ head, `alembic downgrade 0001` xóa cả dữ liệu siêu thị, vai trò, quyền, refresh token và hai bảng
dự án và toàn bộ dữ liệu của chúng. Nâng lại chỉ tạo bảng trống.
Để thử an toàn trên SQLite trong bộ nhớ, chạy từ thư mục gốc sau khi cài requirements.

```powershell
.venv\Scripts\python -m pytest -q -k upgrade_legacy
```

## 5. MongoDB và NoSQL

MongoDB lưu tài liệu BSON trong collection. Một tài liệu có thể chứa mảng hoặc đối tượng
lồng nhau, ví dụ `{"event":"project_created","project_id":7,"tags":["demo"]}`.
Trong bài này, dữ liệu dự án nằm ở MySQL. Backend dùng PyMongo gửi lệnh ping tới MongoDB.

```powershell
docker compose up -d mongodb
docker compose exec mongodb mongosh --eval "db.adminCommand({ping:1})"
```

Kết quả `ok: 1` cho biết MongoDB phản hồi. Kiểm tra thêm `services.mongodb.status`
trong API sức khỏe để xác nhận backend kết nối được bằng cấu hình của ứng dụng.
