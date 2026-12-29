# Bài tập thực tập theo tuần

Mỗi tuần có kho mã nguồn riêng, gồm nhánh `main`, tài liệu và quy trình kiểm thử tự động (CI). Kho tổng dùng Git submodule để lưu đúng phiên bản đã kiểm thử của từng tuần.

| STT | Tuần | Mảng kiến thức | Công nghệ / Kỹ thuật sử dụng | Ghi chú ứng dụng thực tế | Bài tập |
|---|---|---|---|---|---|
| 1 | [01](https://github.com/MaiAnhne/mini-project-week-01) | Môi trường và kiến thức web | Python, HTTP, FastAPI, Pydantic, JWT | REST API, xác thực và xử lý lỗi | Đăng ký, đăng nhập, làm mới và thu hồi token |
| 2 | [02](https://github.com/MaiAnhne/mini-project-week-02) | DevOps và Docker | Compose, Dockerfile, Nginx, Gunicorn | Đóng gói giao diện và máy chủ cho môi trường phát triển và triển khai | Triển khai API, giao diện, MySQL, MongoDB và Redis |
| 3 | [03](https://github.com/MaiAnhne/mini-project-week-03) | Tầng dữ liệu | SQLAlchemy, MySQL, Redis, PyMongo, Alembic | Phân quyền, bộ nhớ đệm và đồng bộ dữ liệu | Quản lý sản phẩm, lưu trạng thái JWT và đồng bộ sang MongoDB hằng ngày |

## Cấu trúc

```text
Weekly-mini-projects/
├── .gitmodules
├── README.md
├── week-01/   README.md và src/
├── week-02/   README.md và src/
└── week-03/   README.md và src/
```

## Lấy mã nguồn

```powershell
git clone --recurse-submodules https://github.com/MaiAnhne/Weekly-mini-projects.git
cd Weekly-mini-projects
git submodule status
```

Nếu đã clone, kiểm tra các thay đổi cục bộ trước rồi chạy các lệnh sau trên nhánh đã có cấu trúc mới.

```powershell
git pull --ff-only
git submodule sync --recursive
git submodule update --init --recursive
```

## Chạy bài tập trên Windows

Mở PowerShell tại thư mục `Weekly-mini-projects`. Đọc hướng dẫn của tuần cần chạy và tạo tệp cấu hình riêng theo mẫu. Không đưa mật khẩu hoặc tệp `.env` lên Git.

| Tuần | Thư mục làm việc | Cách kiểm tra sau khi khởi động |
|---|---|---|
| [01 – API và JWT](https://github.com/MaiAnhne/mini-project-week-01#readme) | `cd week-01/src` | Mở [Swagger](http://127.0.0.1:8000/docs) và gọi `GET /ping`. |
| [02 – Docker](https://github.com/MaiAnhne/mini-project-week-02#readme) | `cd week-02/src` | Mở [trang xác thực](http://localhost/) và kiểm tra kết nối dịch vụ. |
| [03 – Cơ sở dữ liệu](https://github.com/MaiAnhne/mini-project-week-03#readme) | `cd week-03/src` | Mở [Chợ Xanh](http://localhost/) và kiểm tra [ba dịch vụ dữ liệu](http://localhost/api/health/services). |

**Tuần 2 và 3 dùng chung tên container và cổng.** Chỉ chạy một tuần tại một thời điểm. Dùng tên dự án Compose riêng để tách dữ liệu. Khi chuyển tuần, chạy `docker compose down` trong thư mục của tuần đang chạy với đúng tên dự án. Không thêm `-v` nếu cần giữ dữ liệu.

### Dùng lại dữ liệu sau khi chuyển sang submodule

Nếu hệ thống cũ được tạo với tên dự án Compose `auth_api_demo`, các container có thể vẫn gắn đường dẫn cũ như `database/init.sql`. Kiểm tra tên dự án bằng `docker compose ls -a`, sao lưu dữ liệu và đối chiếu cấu hình `week-03/src/.env` trước khi tạo lại container. Khi khởi động, máy chủ sẽ tự chạy Alembic và tác vụ đồng bộ.

```powershell
# Chạy từ thư mục gốc của kho tổng khi dùng lại dự án auth_api_demo
cd week-03/src
$env:COMPOSE_PROJECT_NAME = "auth_api_demo"
docker compose up -d --build --force-recreate
docker compose ps
```

Biến trên có hiệu lực trong cửa sổ PowerShell hiện tại. Khi mở cửa sổ khác, đặt lại cùng tên dự án trước khi dùng Compose.

## Quy trình cập nhật

1. Trong kho của tuần, kiểm tra `git status`. Nếu Git đang ở trạng thái `detached HEAD`, chuyển sang `main` trước khi cập nhật và tạo nhánh tính năng.
2. Ghi lại thay đổi, đẩy nhánh lên GitHub và tạo Pull Request vào `main` của tuần. Kiểm tra CI trước khi hợp nhất.
3. Tại kho tổng, khi các thư mục liên quan đã sạch, cập nhật đúng tuần và duyệt thay đổi. Ví dụ với tuần 3.

```powershell
git switch -c chore/update-week-03
git submodule update --remote --checkout week-03
git diff --submodule
git add week-03
git commit -m "chore: Cập nhật phiên bản tuần 03"
git push -u origin chore/update-week-03
```

Tạo Pull Request vào `develop`, sau đó từ `develop` vào `main`. Kho tổng kiểm tra cấu trúc và phiên bản từng submodule. Mỗi kho con chạy kiểm thử ứng dụng riêng.
