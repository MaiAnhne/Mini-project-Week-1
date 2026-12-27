"""Tạo các bảng xác thực

Mã phiên bản: 0001
Phiên bản trước: 
Ngày tạo: 2026-12-22 16:35:24.683734

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Thông tin phiên bản để Alembic xác định thứ tự cập nhật.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Dùng lại các bảng xác thực mà phiên bản cũ đã tạo khi khởi động."""
    if not op.get_context().as_sql:
        inspector = sa.inspect(op.get_bind())
        expected = {
            "users": {"id", "username", "email", "full_name", "hashed_password",
                      "role", "is_active", "created_at", "updated_at"},
            "revoked_tokens": {"id", "jti", "token_type", "revoked_at", "expires_at"},
        }
        if set(inspector.get_table_names()).intersection(expected):
            for table, columns in expected.items():
                if not inspector.has_table(table) or {
                    col["name"] for col in inspector.get_columns(table)
                } != columns:
                    raise RuntimeError(f"Check legacy schema before migrating {table}")
            return
    # Bắt đầu các lệnh do Alembic tạo tự động.
    op.create_table('revoked_tokens',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('jti', sa.String(length=64), nullable=False),
    sa.Column('token_type', sa.String(length=20), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_revoked_tokens_id'), 'revoked_tokens', ['id'], unique=False)
    op.create_index(op.f('ix_revoked_tokens_jti'), 'revoked_tokens', ['jti'], unique=True)
    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('username', sa.String(length=50), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('full_name', sa.String(length=100), nullable=True),
    sa.Column('hashed_password', sa.String(length=255), nullable=False),
    sa.Column('role', sa.String(length=20), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)
    # Kết thúc các lệnh do Alembic tạo tự động.


def downgrade() -> None:
    """Khôi phục cấu trúc cơ sở dữ liệu của phiên bản trước."""
    # Bắt đầu các lệnh do Alembic tạo tự động.
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
    op.drop_index(op.f('ix_revoked_tokens_jti'), table_name='revoked_tokens')
    op.drop_index(op.f('ix_revoked_tokens_id'), table_name='revoked_tokens')
    op.drop_table('revoked_tokens')
    # Kết thúc các lệnh do Alembic tạo tự động.
