"""${message}

Mã phiên bản: ${up_revision}
Phiên bản trước: ${down_revision | comma,n}
Ngày tạo: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# Thông tin phiên bản để Alembic xác định thứ tự cập nhật.
revision: str = ${repr(up_revision)}
down_revision: Union[str, Sequence[str], None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    """Nâng cấp cấu trúc cơ sở dữ liệu."""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Khôi phục cấu trúc cơ sở dữ liệu của phiên bản trước."""
    ${downgrades if downgrades else "pass"}
