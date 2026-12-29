# Weekly Mini Projects · Bài tập thực tập theo tuần

**Muốn chạy thử giao diện siêu thị?** Chọn [tuần 3](#tuan-03). Bạn có thể chạy từng tuần độc lập, không cần cài lần lượt từ tuần 1.

| Bài tập | Bạn sẽ làm gì? | Công cụ cần có | Mở sau khi chạy |
|---|---|---|---|
| [Tuần 1 · API và JWT](#tuan-01) | Đăng ký, đăng nhập và thử phân quyền bằng FastAPI | Python 3.12, pip | [Swagger](http://127.0.0.1:8000/docs) |
| [Tuần 2 · Docker](#tuan-02) | Chạy giao diện xác thực, API và ba dịch vụ dữ liệu qua Nginx | Docker Desktop | [Trang xác thực](http://localhost/) |
| [Tuần 3 · Cơ sở dữ liệu](#tuan-03) | Quản lý sản phẩm, kiểm tra tồn kho, bộ nhớ đệm và đồng bộ dữ liệu | Docker Desktop | [Chợ Xanh](http://localhost/) |

Các ví dụ dùng **PowerShell trên Windows**. Bạn cần Git để tải mã nguồn. Với tuần 2 và 3, Docker đã đóng gói Python và Node.js trong các container.

## 1. Tải mã nguồn

### Lần đầu sử dụng

Mỗi tuần là một kho Git riêng, được liên kết với kho tổng bằng **Git submodule**. Dùng `--recurse-submodules` để tải cả ba tuần cùng một lần.

```powershell
git clone --recurse-submodules https://github.com/MaiAnhne/Weekly-mini-projects.git
cd Weekly-mini-projects
git submodule status
```

### Đã có dự án trên máy

Mở PowerShell tại thư mục chứa `.gitmodules`. Tên thư mục trên máy có thể khác tên kho GitHub. Nếu đã có mã nguồn, bạn không cần clone lại.

```powershell
git status
git submodule status
```

Nếu thư mục tuần còn trống hoặc có dấu `-` trước mã commit, chạy hai lệnh sau. Nếu đang chỉnh sửa trong một tuần, hãy lưu và commit thay đổi ở kho đó trước khi cập nhật.

```powershell
git submodule sync --recursive
git submodule update --init --recursive
```

Khi tải đủ, bạn sẽ thấy ba dòng tương ứng với `week-01`, `week-02` và `week-03`.

```text
Weekly-mini-projects/
├── .gitmodules
├── README.md
├── week-01/
│   ├── README.md
│   └── src/                 API xác thực và SQLite
├── week-02/
│   ├── README.md
│   └── src/                 Docker Compose, giao diện và API
│       └── docs/            Tài liệu Docker từ buổi 1 đến buổi 8
└── week-03/
    ├── README.md
    └── src/                 Ứng dụng quản lý siêu thị
        └── docs/            Tài liệu cơ sở dữ liệu và kiểm thử
```

## 2. Chọn một tuần để chạy

**Mỗi hướng dẫn bắt đầu từ thư mục gốc của kho tổng.** Trong VS Code, mở thư mục chứa `.gitmodules`, chọn **Terminal → New Terminal** rồi chạy các lệnh của tuần bạn muốn thử. Tệp `.env` của mỗi tuần nằm trong `src` của tuần đó.

<a id="tuan-01"></a>
### Tuần 1 · Chạy FastAPI và thử đăng nhập

**Bước 1.** Tạo môi trường Python và cài thư viện.

```powershell
cd week-01/src
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

**Bước 2.** Mở `week-01/src/.env`. Đặt `SECRET_KEY` riêng để ký JWT và thay `DEFAULT_ADMIN_PASSWORD` trước lần chạy đầu. Giữ `DATABASE_URL=sqlite:///./auth_api.db` để chạy bằng SQLite. Có thể tạo khóa ngẫu nhiên bằng lệnh sau rồi chép kết quả vào `SECRET_KEY`.

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Bước 3.** Chạy máy chủ và giữ cửa sổ này mở.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

1. Mở [trang kiểm tra API](http://127.0.0.1:8000/ping). Nếu nhận được JSON, máy chủ đã phản hồi.
2. Mở [Swagger](http://127.0.0.1:8000/docs), chọn `POST /register` → **Try it out** → nhập thông tin → **Execute**.
3. Gọi `POST /login` bằng tài khoản vừa tạo. Chép giá trị `access_token` vào **Authorize**.
4. Gọi `GET /users/me`. Kết quả phải chứa thông tin tài khoản vừa đăng nhập.

Nhấn **Ctrl+C** để dừng. Để chạy kiểm thử trong cùng thư mục, dùng `.\.venv\Scripts\python.exe -m pytest -q`.

<a id="tuan-02"></a>
### Tuần 2 · Chạy hệ thống xác thực bằng Docker

Mở Docker Desktop, chờ Docker Engine sẵn sàng rồi chạy từ thư mục gốc.

```powershell
cd week-02/src
docker compose version
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Mở `week-02/src/.env` và thay khóa, mật khẩu theo [bảng cấu hình](#cau-hinh). Sau đó chạy trong cùng cửa sổ.

```powershell
docker compose -p week02 up -d --build --wait
docker compose -p week02 ps
```

Mở [trang xác thực](http://localhost/), đăng ký tài khoản rồi đăng nhập và xem hồ sơ. Kiểm tra [trạng thái MySQL, MongoDB và Redis](http://localhost/api/health/services). Khi kết nối đủ, cả ba dịch vụ trả về `ok`.

**Trước khi chuyển sang tuần 3**, chạy lệnh dưới đây tại `week-02/src`. Hai tuần dùng chung tên container và cổng nên không thể chạy đồng thời với cấu hình mặc định.

```powershell
docker compose -p week02 down
```

<a id="tuan-03"></a>
### Tuần 3 · Chạy siêu thị Chợ Xanh

> **Đã có dữ liệu từ dự án cũ?** Xem [cách dùng lại dữ liệu](#du-lieu-cu) trước khi chạy. Tên `week03` bên dưới dành cho môi trường riêng, có thể tạo cơ sở dữ liệu trống.

**Bước 1.** Mở Docker Desktop. Từ thư mục gốc, tạo tệp cấu hình nếu chưa có.

```powershell
cd week-03/src
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

**Bước 2.** Mở `week-03/src/.env`. Thay các giá trị trong [bảng cấu hình](#cau-hinh) và ghi nhớ tài khoản quản trị. Khởi động sáu container.

```powershell
docker compose -p week03 config --quiet
docker compose -p week03 up -d --build --wait
docker compose -p week03 ps
```

**Bước 3.** Mở [Chợ Xanh](http://localhost/) và đăng nhập bằng `DEFAULT_ADMIN_USERNAME` cùng `DEFAULT_ADMIN_PASSWORD` trong tệp vừa cấu hình.

1. Chọn **+ Danh mục**, tạo danh mục **Đồ uống**.
2. Chọn **Thêm sản phẩm** và nhập ví dụ dưới đây. Có thể để trống đường dẫn để hệ thống tự tạo.
3. Chọn **Lưu**, tìm theo SKU rồi sửa tồn kho từ 100 thành 90. Tải lại trang để kiểm tra giá trị mới.

| Tên sản phẩm | SKU | Giá bán (₫) | Tồn kho | Danh mục |
|---|---|---:|---:|---|
| Sữa tươi | MILK001 | 35000 | 100 | Đồ uống |

Tài khoản tự đăng ký chỉ có quyền đọc. Nhân viên `staff` có thể tạo và sửa sản phẩm. Chỉ quản trị viên `admin` được xóa sản phẩm.

**Bước 4.** Kiểm tra [API qua Swagger](http://localhost/api/docs) hoặc dùng các lệnh dưới đây tại `week-03/src`.

```powershell
# Kiểm tra kết nối tới ba dịch vụ dữ liệu
Invoke-RestMethod http://localhost/api/health/services | ConvertTo-Json -Depth 5

# Kiểm tra phiên bản cơ sở dữ liệu và xem nhật ký gần nhất
docker compose -p week03 exec backend alembic current
docker compose -p week03 logs --tail 50 backend

# Dừng ứng dụng khi đã dùng xong và giữ lại dữ liệu
docker compose -p week03 down
```

<a id="cau-hinh"></a>
## 3. Cấu hình và xử lý lỗi

### Các biến cần kiểm tra trong .env

| Biến | Dùng để làm gì? |
|---|---|
| `SECRET_KEY` | Khóa bí mật để ký JWT. Dùng giá trị riêng cho từng môi trường. |
| `DEFAULT_ADMIN_USERNAME`, `DEFAULT_ADMIN_PASSWORD` | Tạo quản trị viên khi chưa có tài khoản quản trị. Đổi tệp sau đó không tự đổi mật khẩu đã lưu. |
| `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD` | Khởi tạo MySQL cho tuần 2 và 3. Khi dùng lại volume, giữ thông tin khớp với cơ sở dữ liệu cũ. |
| `MONGO_INITDB_ROOT_USERNAME`, `MONGO_INITDB_ROOT_PASSWORD` | Tài khoản kết nối MongoDB cho tuần 2 và 3. |

Chỉ chia sẻ `.env.example`. Không đưa `.env`, mật khẩu hoặc token lên GitHub.

<a id="du-lieu-cu"></a>
### Dùng lại dữ liệu từ dự án auth_api_demo

Nếu trước đây bạn chạy Docker Compose ở thư mục gốc, container cũ có thể vẫn trỏ đến `database/init.sql` và báo lỗi khi khởi động MySQL.

1. Chạy `docker compose ls -a` và `docker volume ls` để xác nhận tên dự án và volume cũ.
2. Sao lưu dữ liệu. Kiểm tra `week-03/src/.env` có đúng thông tin đăng nhập cũ. Khi khởi động, ứng dụng tự cập nhật cấu trúc cơ sở dữ liệu bằng Alembic và có thể chạy đồng bộ sang MongoDB.
3. Nếu tên dự án cũ là `auth_api_demo`, chạy từ thư mục gốc như sau.

```powershell
cd week-03/src
docker compose -p auth_api_demo up -d --build --force-recreate --wait
docker compose -p auth_api_demo ps
```

Dùng cùng tên `-p auth_api_demo` cho các lệnh xem nhật ký và dừng hệ thống. **Không thêm `-v` vào lệnh `down` nếu muốn giữ volume.**

### Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Thư mục tuần trống | Tại kho tổng, chạy `git submodule update --init --recursive`. |
| Compose báo không tìm thấy tệp cấu hình | Kiểm tra `Get-Location`. Tệp `docker-compose.yml` nằm trong `week-02/src` hoặc `week-03/src`. |
| Không kết nối được Docker Engine | Mở Docker Desktop và chờ `docker info` trả về thông tin máy chủ. |
| Trùng tên container hoặc cổng | Dùng `docker compose ls -a` và `docker ps -a` để xác định hệ thống đang chiếm cổng. Dừng đúng dự án trước khi đổi tuần. |
| Máy chủ báo `unhealthy` | Tại thư mục đang chạy, xem `docker compose -p week03 logs --tail 100 backend mysql`. Thay `week03` bằng tên dự án thực tế. |
| Không thấy sản phẩm cũ | Kiểm tra tên dự án sau `-p` và các volume đang được dùng trước khi tạo dữ liệu mới. |

## 4. Tài liệu theo tuần

| Tuần | Đọc trên GitHub | Đường dẫn trên máy |
|---|---|---|
| 1 | [API, phân quyền và cách thử JWT](https://github.com/MaiAnhne/mini-project-week-01/blob/main/src/README.md) | `week-01/src/README.md` |
| 2 | [8 buổi Docker, Nginx, triển khai và giám sát](https://github.com/MaiAnhne/mini-project-week-02/tree/main/src/docs) | `week-02/src/docs/` |
| 3 | [SQLAlchemy và Alembic](https://github.com/MaiAnhne/mini-project-week-03/blob/main/src/docs/t3-database.md) | `week-03/src/docs/t3-database.md` |
| 3 | [Kiểm thử siêu thị, Redis và đồng bộ MongoDB](https://github.com/MaiAnhne/mini-project-week-03/blob/main/src/docs/t3-sieu-thi.md) | `week-03/src/docs/t3-sieu-thi.md` |

## 5. Cập nhật mã nguồn và đóng góp

**Lấy phiên bản mới nhất đã được kho tổng ghi nhận.** Kiểm tra và lưu các thay đổi trong từng tuần trước khi chạy tại thư mục gốc.

```powershell
git switch main
git pull --ff-only origin main
git submodule sync --recursive
git submodule update --init --recursive
git submodule status
```

**Khi sửa bài tập**, vào kho tuần tương ứng, chuyển sang `main`, cập nhật và tạo nhánh tính năng. Tạo Pull Request vào `main` của tuần đó. Sau khi hợp nhất và kiểm tra CI, quay về kho tổng để cập nhật tham chiếu. Dưới đây là ví dụ cho tuần 3.

```powershell
git switch develop
git pull --ff-only origin develop
git switch -c chore/update-week-03
git submodule update --remote --checkout week-03
git diff --submodule
git add week-03
git commit -m "chore: Cập nhật phiên bản tuần 03"
git push -u origin chore/update-week-03
```

Tạo Pull Request vào `develop`, sau đó từ `develop` vào `main`. Kho tổng kiểm tra các tham chiếu submodule. Mỗi kho tuần có quy trình kiểm thử riêng.
