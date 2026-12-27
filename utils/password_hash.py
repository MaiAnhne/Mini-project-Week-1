from __future__ import annotations

import bcrypt


def hash_password(plain_password: str) -> str:  # Băm mật khẩu trước khi lưu
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:  # Đối chiếu mật khẩu nhập vào với giá trị đã băm
    if not plain_password or not hashed_password:
        return False
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )
