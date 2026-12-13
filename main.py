from __future__ import annotations

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from models.user_model import SessionLocal, User, init_db
from routers.auth import router as auth_router
from routers.users import router as users_router
from utils.jwt_handler import cleanup_expired_revoked_tokens
from utils.password_hash import hash_password

load_dotenv()


def configure_logging() -> logging.Logger:
    """Configure console and rotating file logging for the application."""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger("auth_api")
    root_logger.setLevel(logging.INFO)

    if not root_logger.handlers:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)

        file_handler = RotatingFileHandler(
            log_dir / "app.log",
            maxBytes=2 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)

        root_logger.addHandler(stream_handler)
        root_logger.addHandler(file_handler)

    return root_logger


logger = configure_logging()


def seed_default_admin() -> None:
    """Ensure a default administrator account exists for initial setup and testing."""
    admin_username = os.getenv("DEFAULT_ADMIN_USERNAME", "admin")
    admin_email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@example.com")
    admin_password = os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@123")
    admin_full_name = os.getenv("DEFAULT_ADMIN_FULL_NAME", "System Administrator")

    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if existing_admin is None:
            user = User(
                username=admin_username,
                email=admin_email,
                full_name=admin_full_name,
                hashed_password=hash_password(admin_password),
                role="admin",
                is_active=True,
            )
            db.add(user)
            db.commit()
            logger.info("Seeded default admin account username=%s", admin_username)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize database tables, purge expired tokens, and seed default data on startup."""
    init_db()
    seed_default_admin()
    db = SessionLocal()
    try:
        cleanup_expired_revoked_tokens(db)
    finally:
        db.close()
    logger.info("Auth API Demo startup complete")
    yield
    logger.info("Auth API Demo shutdown complete")


def parse_cors_origins(raw_origins: str | None = None) -> list[str]:
    """Parse comma-separated CORS origins from env, defaulting to wildcard."""
    value = raw_origins if raw_origins is not None else os.getenv("CORS_ALLOW_ORIGINS", "*")
    origins = [origin.strip() for origin in value.split(",") if origin.strip()]
    return origins or ["*"]


app = FastAPI(
    title=os.getenv("APP_NAME", "Auth API Demo"),
    version=os.getenv("APP_VERSION", "1.0.0"),
    description=(
        "RESTful Authentication & User Management API built with FastAPI, "
        "JWT (access & refresh tokens), token revocation, and role-based access control."
    ),
    lifespan=lifespan,
)

cors_origins = parse_cors_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    # Browsers reject wildcard '*' paired with Allow-Credentials: true.
    allow_credentials="*" not in cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """Attach a unique request ID and log request/response timing."""
    request_id = str(uuid.uuid4())[:8]
    request.state.request_id = request_id
    start = time.perf_counter()

    response = await call_next(request)

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(duration_ms)

    client_host = request.client.host if request.client else "unknown"
    logger.info(
        "[%s] %s %s -> %s (%.2f ms) ip=%s",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        client_host,
    )
    return response


def _build_error_response(
    request: Request,
    status_code: int,
    message: str,
    details: object | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a standardized REST error response envelope."""
    error_body: dict[str, object] = {
        "code": status_code,
        "message": message,
        "path": str(request.url.path),
        "request_id": getattr(request.state, "request_id", None),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if details is not None:
        error_body["details"] = details

    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": error_body},
        headers=headers,
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Format HTTP exceptions into the standard REST error envelope."""
    return _build_error_response(
        request=request,
        status_code=exc.status_code,
        message=str(exc.detail),
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Format Pydantic request validation errors into a readable 422 response."""
    formatted_errors = [
        {
            "field": ".".join(str(loc) for loc in err.get("loc", [])),
            "message": err.get("msg", "Invalid value"),
            "type": err.get("type", "validation_error"),
        }
        for err in exc.errors()
    ]
    return _build_error_response(
        request=request,
        status_code=getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
        message="Request validation failed",
        details=formatted_errors,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Log unexpected server errors and return a safe 500 JSON payload."""
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return _build_error_response(
        request=request,
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Internal server error",
    )


@app.get("/ping", tags=["Health"], summary="Check server health")
def ping() -> dict[str, str]:
    """Health-check endpoint verifying the API server is running."""
    return {
        "status": "ok",
        "message": "pong",
        "service": app.title,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


app.include_router(auth_router)
app.include_router(users_router)
