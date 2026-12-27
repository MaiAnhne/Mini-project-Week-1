"""Cập nhật bảng người dùng và các khóa tham chiếu, giữ nguyên trường role của API."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.mysql import BIGINT

revision = "0005"
down_revision = "0004"


def resize_keys(up):
    if op.get_bind().dialect.name != "mysql":
        return
    refs = [("projects", "owner_id"), ("project_members", "user_id"),
            ("refresh_tokens", "user_id")]
    inspector = sa.inspect(op.get_bind())
    for table, col in refs:
        fk = next(f for f in inspector.get_foreign_keys(table)
                  if f["constrained_columns"] == [col] and f["referred_table"] == "users")
        op.drop_constraint(fk["name"], table, type_="foreignkey")
    target = BIGINT(unsigned=True) if up else sa.Integer()
    for table, col in [("users", "id"), *refs]:
        op.alter_column(table, col, type_=target, existing_nullable=False,
                        autoincrement=table == "users")
    for table, col in refs:
        op.create_foreign_key("fk_" + table + "_user", table, "users", [col], ["id"],
                              ondelete="CASCADE")


def upgrade():
    conn = op.get_bind()
    length = "length" if conn.dialect.name == "sqlite" else "char_length"
    if conn.scalar(sa.text(f"SELECT count(*) FROM users WHERE {length}(email)>100 "
                           "OR role NOT IN (SELECT name FROM roles)")):
        raise RuntimeError("Review emails over 100 characters or unknown roles before upgrade")
    resize_keys(True)
    with op.batch_alter_table("users") as batch:
        batch.alter_column("hashed_password", new_column_name="password_hash",
                           existing_type=sa.String(255), existing_nullable=False)
        batch.alter_column("email", type_=sa.String(100), existing_nullable=False)
        batch.create_foreign_key("fk_users_role", "roles", ["role"], ["name"])


def downgrade():
    if (op.get_bind().scalar(sa.text("SELECT max(id) FROM users")) or 0) > 2147483647:
        raise RuntimeError("User IDs exceed the legacy INT range")
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("fk_users_role", type_="foreignkey")
        batch.alter_column("password_hash", new_column_name="hashed_password",
                           existing_type=sa.String(255), existing_nullable=False)
        batch.alter_column("email", type_=sa.String(255), existing_nullable=False)
    resize_keys(False)
