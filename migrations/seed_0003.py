"""Dữ liệu phân quyền mặc định của phiên bản 0003."""
from alembic import op


def seed_roles():
    roles = ["admin", "staff", "customer", "user"]
    actions = ["read", "create", "update", "delete"]
    for i, role in enumerate(roles, 1):
        op.execute(f"INSERT INTO roles (id,name) VALUES ({i},'{role}')")
    for j, action in enumerate(actions, 1):
        op.execute(f"INSERT INTO permissions (id,name,code) VALUES ({j},'{action} product','product.{action}')")
        for i, count in enumerate([4, 3, 1, 1], 1):
            if j <= count:
                op.execute(f"INSERT INTO role_permissions VALUES ({i},{j})")
