# Auth API Demo

RESTful Authentication & User Management API built with **FastAPI**, **SQLAlchemy**, **PyJWT**, and **bcrypt**.

## Project Structure

```text
auth_api_demo/
├── main.py                  # FastAPI app, logging, middleware, REST exception handlers, /ping
├── routers/
│   ├── __init__.py
│   ├── auth.py              # /register, /login, /token/refresh, /logout
│   └── users.py             # /users/me, /users/all (admin), /users/{id}/role, /users/{id}
├── schemas/
│   ├── __init__.py
│   ├── user_schema.py       # Pydantic request/response models for users
│   └── token_schema.py      # Pydantic models for JWT token responses & requests
├── utils/
│   ├── __init__.py
│   ├── jwt_handler.py       # JWT creation, verification, revocation blacklist, auth dependencies
│   └── password_hash.py     # bcrypt password hashing & verification
├── models/
│   ├── __init__.py
│   └── user_model.py        # SQLAlchemy User & RevokedToken models + DB session setup
├── tests/
│   └── test_api.py          # Automated pytest suite covering auth, JWT, RBAC & CRUD
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## API Endpoints

| Endpoint | Method | Description | Auth Required |
|---|---|---|---|
| `/ping` | `GET` | Health check | No |
| `/register` | `POST` | Register a new user account | No |
| `/login` | `POST` | Login and receive `access_token` + `refresh_token` | No |
| `/token/refresh` | `POST` | Issue a new `access_token` from `refresh_token` | No |
| `/users/me` | `GET` | Get current authenticated user info | Yes (`Bearer`) |
| `/users/me` | `PUT` | Update current user profile (`full_name`, `email`) | Yes (`Bearer`) |
| `/users/all` | `GET` | List all users (**Admin only**) | Yes (`Bearer` + `admin`) |
| `/users/{user_id}/role` | `PATCH` | Update user role (**Admin only**) | Yes (`Bearer` + `admin`) |
| `/users/{user_id}` | `DELETE` | Delete user account (**Admin only**) | Yes (`Bearer` + `admin`) |
| `/logout` | `POST` | Logout and revoke token(s) | Yes (`Bearer`) |

## Quick Start

### 1. Create virtual environment & install dependencies

```bash
cd auth_api_demo
python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### 2. Configure environment variables (optional)

Copy `.env.example` to `.env` (or export variables directly) and change `SECRET_KEY` before deploying.

### 3. Run the development server

```bash
uvicorn main:app --reload
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### 4. Default Admin Account

On startup, if no `admin` user exists in the database, a default admin account is seeded automatically:
- **Username**: `admin` (override via `DEFAULT_ADMIN_USERNAME`)
- **Email**: `admin@example.com` (override via `DEFAULT_ADMIN_EMAIL`)
- **Password**: `Admin@123` (override via `DEFAULT_ADMIN_PASSWORD`)

### 5. Run Tests

```bash
pytest -v
```

## Key Features

- **JWT Workflow**: Separate `access` (30 min) and `refresh` (7 days) tokens with `jti`, `iat`, `exp`, `type`, and `sub` claims.
- **Token Revocation on Logout**: Revoked `jti` values are persisted in the `revoked_tokens` table so logged-out tokens cannot be reused.
- **Standard REST Error Responses**: Uniform JSON error envelope (`code`, `message`, `path`, `request_id`, `timestamp`, `details`).
- **Structured Logging**: Logs requests, durations, and auth events to both console and `logs/app.log` with `X-Request-ID` tracing.
