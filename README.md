# Mini Projects · Bài tập thực tập

Mỗi tuần là một Git submodule có nhánh main, mã nguồn, hướng dẫn và CI riêng. Repo tổng ghim phiên bản của từng tuần để người khác có thể lấy đúng bản đã kiểm thử.

| STT | Tuần | Mảng kiến thức | Công nghệ / Kỹ thuật sử dụng | Ghi chú ứng dụng thực tế | Bài tập |
|---|---|---|---|---|---|
| 1 | [01](https://github.com/MaiAnhne/mini-project-week-01) | Môi trường và kiến thức web | Python, HTTP, FastAPI, Pydantic, JWT | REST API, xác thực và xử lý lỗi | Đăng ký, đăng nhập, làm mới và thu hồi token |
| 2 | [02](https://github.com/MaiAnhne/mini-project-week-02) | DevOps và Docker | Compose, Dockerfile, Nginx, Gunicorn | Đóng gói frontend và backend cho dev và production | Triển khai API, frontend, MySQL, MongoDB và Redis |
| 3 | [03](https://github.com/MaiAnhne/mini-project-week-03) | Database Layer | SQLAlchemy, MySQL, Redis, PyMongo, Alembic | Phân quyền, cache và đồng bộ dữ liệu | CRUD sản phẩm, cache JWT và đồng bộ sang MongoDB hằng ngày |

## Cấu trúc

```text
Mini-project-Week-1/
├── .gitmodules
├── README.md
├── week-01/   README.md và src/
├── week-02/   README.md và src/
└── week-03/   README.md và src/
```

## Lấy mã nguồn

```powershell
git clone --recurse-submodules https://github.com/MaiAnhne/Mini-project-Week-1.git
cd Mini-project-Week-1
git submodule status
```

Nếu đã clone, kiểm tra các thay đổi cục bộ trước rồi chạy các lệnh sau trên nhánh đã có cấu trúc mới.

```powershell
git pull --ff-only
git submodule sync --recursive
git submodule update --init --recursive
```

## Chạy bài tập

Mở README trong thư mục tuần tương ứng. Chạy lệnh từ thư mục mã nguồn của tuần, không chạy Docker Compose ở repo tổng. Tạo cấu hình riêng từ tệp mẫu của mỗi tuần và giữ bí mật ngoài Git.

- Tuần 1 dùng FastAPI độc lập.
- Tuần 2 và 3 sử dụng cùng tên container và cổng. Dừng stack cũ trước khi đổi tuần. Dùng tên dự án Compose riêng như `docker compose -p week02 up -d --build` và `docker compose -p week03 up -d --build` để tách volume. Nếu cần dùng lại volume cũ, giữ đúng tên dự án Compose đã tạo volume đó.

## Quy trình cập nhật

1. Trong repo tuần, kiểm tra `git status`, chuyển sang main, cập nhật và tạo nhánh tính năng. Sau khi clone repo tổng, submodule có thể ở detached HEAD.
2. Commit, push nhánh và tạo Pull Request tại repo tuần. Sau khi merge vào main, kiểm tra CI.
3. Tại repo tổng, khi các thư mục liên quan đã sạch, cập nhật đúng tuần và duyệt thay đổi. Ví dụ với tuần 3.

```powershell
git switch -c chore/update-week-03
git submodule update --remote --checkout week-03
git diff --submodule
git add week-03
git commit -m "chore: Cập nhật phiên bản tuần 03"
git push -u origin chore/update-week-03
```

Tạo Pull Request vào develop rồi từ develop vào main. Workflow repo tổng kiểm tra từng commit tham chiếu và cấu trúc thư mục. Workflow mỗi tuần kiểm thử ứng dụng ở repo tương ứng.
