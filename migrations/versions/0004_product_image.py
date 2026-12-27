"""Thêm trường ảnh sản phẩm không bắt buộc."""
from alembic import op
import sqlalchemy as sa
from migrations.seed_0003 import seed_roles

revision = "0004"
down_revision = "0003"


def upgrade():
    # Một số bản 0003 đã tạo cột ảnh nhưng chưa khởi tạo dữ liệu phân quyền.
    if not op.get_context().as_sql:
        conn = op.get_bind()
        columns = sa.inspect(conn).get_columns("products")
        image = next((col for col in columns if col["name"] == "image_url"), None)
        if image and not (
            isinstance(image["type"], sa.VARCHAR)
            and image["type"].length == 1024 and image["nullable"]
        ):
            raise RuntimeError("Cột products.image_url hiện có phải là VARCHAR(1024) NULL")
        tables = ("roles", "permissions", "role_permissions")
        if all(conn.scalar(sa.text(f"SELECT 1 FROM {table} LIMIT 1")) is None for table in tables):
            seed_roles()
        if image:
            return
    op.add_column("products", sa.Column("image_url", sa.String(1024)))


def downgrade():
    op.drop_column("products", "image_url")
