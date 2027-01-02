# Weekly Mini Projects

Bốn tuần thực hành theo từng bước xây dựng một ứng dụng web, từ xác thực người dùng bằng JWT đến triển khai bằng Docker và quản lý hàng hóa trong siêu thị **Chợ Xanh**.

Tuần 4 dùng API tuần 1 cho hồ sơ và API tuần 3 cho dashboard. Để trải nghiệm ứng dụng siêu thị, hãy chạy thẳng **tuần 3**. Không cần cài Python hay Node.js trên máy khi chạy bằng Docker.

| Tuần | Nội dung thực hành | Tài liệu |
| --- | --- | --- |
| 1 · API | Đăng ký, đăng nhập và phân quyền với FastAPI, JWT và SQLite | [Thử API bằng Swagger](https://github.com/MaiAnhne/mini-project-week-01/blob/main/src/README.md) |
| 2 · Docker | Chạy giao diện, API và các dịch vụ dữ liệu qua Nginx | [Docker Compose và triển khai](https://github.com/MaiAnhne/mini-project-week-02/tree/main/src/docs) |
| 3 · Cơ sở dữ liệu | Quản lý sản phẩm trong MySQL, lưu đệm bằng Redis và đồng bộ sang MongoDB | [SQLAlchemy và Alembic](https://github.com/MaiAnhne/mini-project-week-03/blob/main/src/docs/t3-database.md) · [Kiểm thử Chợ Xanh](https://github.com/MaiAnhne/mini-project-week-03/blob/main/src/docs/t3-sieu-thi.md) |
| 4 · Next.js 15 (buổi 1–5) | App Router, React Hooks, JWT, dashboard quản lý kho, phân trang, cuộn ảo, Recharts và Mermaid | [Hướng dẫn tuần 4](https://github.com/MaiAnhne/mini-project-week-04#readme) |

## Tải mã nguồn

Các lệnh dưới đây dùng **PowerShell trên Windows**. Cài [Git](https://git-scm.com/downloads/win), mở PowerShell tại nơi muốn lưu dự án rồi chạy hai lệnh sau. Git sẽ tự tạo thư mục `Weekly-mini-projects` và tải cả bốn dự án con.

```powershell
git -c core.autocrlf=false clone --recurse-submodules https://github.com/MaiAnhne/Weekly-mini-projects.git
cd Weekly-mini-projects
```

Mỗi thư mục `week-01`, `week-02`, `week-03` và `week-04` là một Git submodule. Tùy chọn `--recurse-submodules` tải đúng phiên bản của từng tuần. Tùy chọn `core.autocrlf=false` giữ dấu xuống dòng của các tập lệnh Linux khi tải trên Windows.

**Chọn hướng dẫn bên dưới.** Mỗi hướng dẫn bắt đầu tại thư mục `Weekly-mini-projects`. Tuần 2 và 3 cần [Docker Desktop](https://www.docker.com/products/docker-desktop/) đang chạy ở chế độ Linux containers. Hai tuần dùng chung tên container và cổng mạng, vì vậy hãy dừng tuần đang chạy trước khi chuyển tuần.

## Chạy Chợ Xanh · Tuần 3

### 1. Tạo cấu hình

```powershell
cd week-03/src
Copy-Item .env.example .env
notepad .env
```

Trong tệp `.env`, giữ nguyên tên biến và thay giá trị sau dấu `=`. Lưu tệp trước khi khởi động.

| Biến | Cách thiết lập |
| --- | --- |
| `DEFAULT_ADMIN_USERNAME`, `DEFAULT_ADMIN_PASSWORD` | Chọn tên đăng nhập và mật khẩu quản trị để dùng khi mở Chợ Xanh lần đầu. |
| `SECRET_KEY` | Dùng chuỗi ngẫu nhiên riêng dài ít nhất 32 ký tự để ký JWT. |
| `MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD`, `MONGO_INITDB_ROOT_PASSWORD` | Đặt mật khẩu khác nhau. Dùng chữ và số ngẫu nhiên để tránh ký tự đặc biệt trong URL kết nối. |

Giữ tệp `.env` trên máy và không đưa lên Git. Tài khoản quản trị được tạo khi khởi tạo dữ liệu. Sửa `.env` sau đó không tự đổi mật khẩu của tài khoản đã tạo.

### 2. Khởi động

```powershell
docker compose -p week03 up -d --build --wait
docker compose -p week03 ps
```

Lần đầu, Docker cần tải các image và dựng ứng dụng. Khi cả sáu dịch vụ đã chạy, mở [Chợ Xanh](http://localhost/) và đăng nhập bằng tài khoản quản trị vừa cấu hình.

### 3. Thử quản lý sản phẩm

1. Tạo danh mục **Đồ uống**.
2. Thêm sản phẩm **Trà xanh** với mã SKU `TRA-001`, giá bán `15000` và tồn kho `20`.
3. Tìm sản phẩm theo tên, sửa tồn kho thành `18` rồi tải lại trang. Số lượng hiển thị sau khi tải lại phải là `18`.

Có thể kiểm tra trực tiếp [kết nối MySQL, MongoDB và Redis](http://localhost/api/health/services) hoặc mở [Swagger](http://localhost/api/docs) để thử từng API.

### 4. Dừng ứng dụng

Chạy lệnh sau tại `week-03/src` để dừng các dịch vụ và giữ lại dữ liệu trong Docker volume.

```powershell
docker compose -p week03 down
```

Để mở lại, chạy `docker compose -p week03 up -d --wait` trong cùng thư mục.

## Chạy API xác thực · Tuần 1

Cài [Python 3.12](https://www.python.org/downloads/) kèm Python Launcher. Tuần này dùng SQLite và có thể chạy trực tiếp trên máy.

```powershell
cd week-01/src
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Đặt `SECRET_KEY` và `DEFAULT_ADMIN_PASSWORD` riêng, giữ `DATABASE_URL=sqlite:///./auth_api.db` rồi lưu tệp. Khởi động API bằng lệnh sau.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Mở [Swagger](http://127.0.0.1:8000/docs), đăng ký tài khoản, đăng nhập và dùng access token để thử `GET /users/me`. Nhấn `Ctrl+C` trong PowerShell để dừng máy chủ.

## Chạy ứng dụng xác thực bằng Docker · Tuần 2

```powershell
cd week-02/src
Copy-Item .env.example .env
notepad .env
```

Đặt khóa JWT, tài khoản quản trị và mật khẩu cơ sở dữ liệu theo bảng cấu hình ở tuần 3. Lưu tệp rồi chạy hai lệnh sau.

```powershell
docker compose -p week02 up -d --build --wait
docker compose -p week02 ps
```

Mở [trang xác thực](http://localhost/), đăng ký tài khoản, đăng nhập và xem hồ sơ. Khi hoàn tất, dừng các dịch vụ tại `week-02/src`.

```powershell
docker compose -p week02 down
```

## Chạy dashboard quản lý kho · Tuần 4, buổi 3–5

Dashboard là chế độ mặc định. Khởi động Chợ Xanh theo hướng dẫn tuần 3. Dùng Node.js 22 và mở PowerShell mới tại thư mục `Weekly-mini-projects`. Nếu giao diện buổi 2 đang chạy, dừng bằng Ctrl+C trước khi chuyển chế độ.

```powershell
cd week-04/src/frontend
npm ci
$env:API_BASE_URL = "http://127.0.0.1/api"
$env:WEEK01_AUTH_ONLY = "false"
npm run dev
```

Mở [Dashboard](http://localhost:3000/dashboard) và đăng nhập bằng tài khoản tuần 3. Thử lọc các mặt hàng sắp hết hoặc chuyển giao diện sáng và tối. Các biến trên chỉ áp dụng trong cửa sổ PowerShell hiện tại.

[Hướng dẫn demo và giải thích kiến trúc](week-04/docs/bao-ve-dashboard.md)

## Chạy giao diện tài khoản · Tuần 4, buổi 1–2

Khởi động API theo hướng dẫn tuần 1 và giữ cửa sổ đó mở. Dùng Node.js 22, mở cửa sổ PowerShell thứ hai tại thư mục `Weekly-mini-projects`.

```powershell
cd week-04/src/frontend
if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
$env:WEEK01_AUTH_ONLY = "true"
$env:API_BASE_URL = "http://127.0.0.1:8000"
npm ci
npm run dev
```

Mở [Đăng nhập](http://localhost:3000/login) và chọn Đăng ký nếu chưa có tài khoản. Sau khi đăng nhập, trang được bảo vệ `/dashboard` hiển thị hồ sơ lấy từ FastAPI tuần 1. Đăng xuất rồi mở lại trang để kiểm tra chuyển hướng.

## Khi gặp lỗi

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| Thư mục các tuần trống | Tại `Weekly-mini-projects`, chạy `git -c core.autocrlf=false submodule update --init --recursive`. |
| Docker báo cổng hoặc tên container đang được sử dụng | Chạy `docker ps` để xác định dịch vụ đang chiếm cổng. Nếu đang chạy tuần khác, dùng lệnh dừng của tuần đó trong đúng thư mục. |
| Backend báo `unhealthy` | Tại `week-03/src`, chạy `docker compose -p week03 logs --tail 100 backend mysql`. Với tuần 2, chạy tại `week-02/src` và thay `week03` bằng `week02`. |

## Đóng góp

Thay đổi mã nguồn của tuần nào thì mở pull request vào `main` của kho tuần đó. Sau khi hợp nhất, cập nhật tham chiếu submodule trong kho tổng. Với kho tổng, mở pull request từ nhánh làm việc vào `develop`, kiểm tra rồi mới hợp nhất `develop` vào `main`.
