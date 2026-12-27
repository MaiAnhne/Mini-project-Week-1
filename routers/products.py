import logging
from datetime import datetime
from decimal import Decimal
from time import perf_counter
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.user_model import Category, Permission, Product, Role, User, get_db
from utils import cache
from utils.jwt_handler import get_current_user

router = APIRouter(tags=["Products"])
logger = logging.getLogger("auth_api.products")
KEY = "products:list"
DB = Annotated[Session, Depends(get_db)]
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class CategoryInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=150)
    slug: str = Field(min_length=1, max_length=150)
    description: str | None = None
    parent_id: int | None = Field(None, gt=0)


class ProductInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    sku: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=255)
    description: str | None = None
    price: Money
    cost_price: Money | None = None
    category_id: int | None = Field(None, gt=0)
    stock: int = Field(0, ge=0, le=2147483647)
    attributes: dict | None = None
    image_url: str | None = Field(None, max_length=1024)
    status: Literal["active", "inactive", "archived"] = "active"


class ProductView(ProductInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


catalog = TypeAdapter(list[ProductView])


def require(action):
    def check(db: DB, user: User = Depends(get_current_user)):
        query = select(Role.id).join(Role.permissions).where(
            Role.name == user.role, Permission.code == "product." + action
        )
        if db.scalar(query) is None:
            raise HTTPException(403, "Permission denied")
    return [Depends(check)]


def find(db, product_id):
    item = db.get(Product, product_id)
    if item is None:
        raise HTTPException(404, "Product not found")
    return item


def commit(db):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Duplicate SKU/slug or invalid reference") from exc


@router.get("/categories", dependencies=require("read"))
def categories(db: DB):
    return [{"id": row.id, "name": row.name, "parent_id": row.parent_id}
            for row in db.scalars(select(Category).order_by(Category.name))]


@router.post("/categories", dependencies=require("create"), status_code=201)
def add_category(data: CategoryInput, db: DB):
    if data.parent_id and not db.get(Category, data.parent_id):
        raise HTTPException(422, "Unknown parent")
    row = Category(**data.model_dump())
    db.add(row)
    commit(db)
    return {"id": row.id, **data.model_dump()}


def save(data, db, item):
    if data.category_id and not db.get(Category, data.category_id):
        raise HTTPException(422, "Unknown category")
    for field, value in data.model_dump().items():
        setattr(item, field, value)
    db.add(item)
    commit(db)
    invalidate()
    db.refresh(item)
    return item


def invalidate():
    cache.call("incr", KEY + ":version")
    cache.call("delete", KEY)


@router.post("/products", dependencies=require("create"), status_code=201)
def create(data: ProductInput, db: DB) -> ProductView:
    return save(data, db, Product())


@router.put("/products/{product_id}", dependencies=require("update"))
def replace(product_id: int, data: ProductInput, db: DB) -> ProductView:
    return save(data, db, find(db, product_id))


@router.delete("/products/{product_id}", dependencies=require("delete"), status_code=204)
def delete(product_id: int, db: DB):
    db.delete(find(db, product_id))
    commit(db)
    invalidate()


@router.get("/products/{product_id}", dependencies=require("read"))
def detail(product_id: int, db: DB) -> ProductView:
    return find(db, product_id)


@router.get("/products", dependencies=require("read"))
def products(db: DB, response: Response) -> list[ProductView]:
    start = perf_counter()
    values = cache.call("mget", [KEY, KEY + ":version"])
    rows = None
    state = "BYPASS" if values is None else "MISS"
    if values and values[0]:
        try:
            rows = catalog.validate_json(values[0])
            state = "HIT"
        except ValidationError:
            logger.warning("Invalid cached product list")
    if rows is None:
        query_start = perf_counter()
        items = db.scalars(select(Product).order_by(Product.id)).all()
        logger.info("SELECT products rows=%d query_ms=%.3f", len(items),
                    (perf_counter() - query_start) * 1000)
        rows = catalog.validate_python(items)
        if values:
            # Chỉ ghi vào bộ nhớ đệm nếu dữ liệu chưa thay đổi trong lúc truy vấn.
            cache.call("eval", """
                if (redis.call('GET', KEYS[2]) or '0') == ARGV[1] then
                    return redis.call('SET', KEYS[1], ARGV[2], 'EX', 30)
                end
            """, 2, KEY, KEY + ":version", values[1] or "0", catalog.dump_json(rows))
    response.headers["X-Cache"] = state
    logger.info("GET products cache=%s elapsed_ms=%.3f", state, (perf_counter()-start)*1000)
    return rows
