"""Tạo bảng dự án và thành viên

Mã phiên bản: 0002
Phiên bản trước: 0001
Ngày tạo: 2026-12-22 16:35:47.591462

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Thông tin phiên bản để Alembic xác định thứ tự cập nhật.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Nâng cấp cấu trúc cơ sở dữ liệu."""
    # Bắt đầu các lệnh do Alembic tạo tự động.
    op.create_table('projects',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_projects_owner_id'), 'projects', ['owner_id'], unique=False)
    op.create_table('project_members',
    sa.Column('project_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('project_id', 'user_id')
    )
    op.create_index(op.f('ix_project_members_user_id'), 'project_members', ['user_id'], unique=False)
    # Kết thúc các lệnh do Alembic tạo tự động.


def downgrade() -> None:
    """Khôi phục cấu trúc cơ sở dữ liệu của phiên bản trước."""
    # Bắt đầu các lệnh do Alembic tạo tự động.
    op.drop_table('project_members')
    op.drop_table('projects')
    # Kết thúc các lệnh do Alembic tạo tự động.
