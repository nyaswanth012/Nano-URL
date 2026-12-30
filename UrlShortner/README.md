# NanoUrl — Python (FastAPI) URL Shortener

Production-ready full-stack URL Shortener built with **Python, FastAPI, SQLAlchemy, and JWT Authentication**. Includes both a **REST API** (compatible with the React `frontend/`) and a **built-in Python web UI** served at `/`.

## Tech Stack

- **Backend**: Python 3.10+, FastAPI, Uvicorn
- **Auth & Security**: `python-jose` (HS256 JWT access + rotating refresh tokens), `bcrypt`
- **Database / ORM**: SQLAlchemy 2.0 (SQLite default for local dev; MySQL/PostgreSQL supported via `DATABASE_URL`)
- **Validation**: Pydantic v2
- **Async Analytics**: FastAPI `BackgroundTasks` with isolated DB sessions
- **API Docs**: Built-in OpenAPI / Swagger (`/docs`, `/swagger-ui.html`, `/api-docs`)
- **ID Generation**: Cryptographically secure 6-char Base62 codes with distributed Snowflake ID fallback
- **Web UI**: Built-in Jinja2 template + CSS/JS at `/` (plus optional React UI in `../frontend`)
- **Testing**: Python `unittest` + FastAPI `TestClient`

## Project Structure

```
UrlShortner/
├── app/
│   ├── main.py                  # FastAPI app, lifespan, CORS, Swagger, web UI routes
│   ├── config.py                # Pydantic BaseSettings (.env configuration)
│   ├── database.py              # SQLAlchemy engine, session factory, role seeding
│   ├── models.py                # ORM models (Role, User, RefreshToken, Url, Analytics)
│   ├── schemas.py               # Pydantic v2 request/response DTOs
│   ├── security.py              # bcrypt hashing, JWT encode/decode, auth guards
│   ├── exceptions.py            # Custom exceptions & global JSON error handlers
│   ├── routers/                 # auth, urls, redirect, admin endpoints
│   ├── services/                # Business logic layer
│   ├── utils/                   # Base62Encoder, SnowflakeIdGenerator, ShortCodeGenerator, UserAgentParser
│   ├── templates/index.html     # Built-in web UI
│   └── static/                  # CSS & JS for built-in web UI
├── tests/                       # Unit and end-to-end API integration tests
├── run.py                       # Local dev server launcher
├── requirements.txt
├── .env.example
├── Dockerfile
└── docker-compose.yml
```

## Quick Start

```powershell
cd UrlShortner
python run.py
```

Or with Uvicorn directly:

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload
```

- **Web Console UI**: http://127.0.0.1:8080/ (or http://localhost:8080/)
- **Swagger UI**: http://127.0.0.1:8080/docs (or `/swagger-ui.html`)
- **OpenAPI JSON**: http://127.0.0.1:8080/api-docs
- **Health Check**: http://127.0.0.1:8080/health

> **Admin Account**: Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` (see `.env.example`) to automatically seed an admin user on startup.

## API Endpoints

- **Auth (`/api/v1/auth`)**: `POST /signup`, `POST /login`, `POST /refresh`
- **URLs (`/api/v1/urls`)**: `POST /public`, `POST /`, `GET /`, `GET /search?keyword=...`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}`
- **Redirect (`/r`)**: `GET /{shortCode}` → `302 Found` + async analytics logging
- **Admin (`/api/v1/admin`, `ROLE_ADMIN`)**: `GET /users`, `PUT /users/{userId}/block`, `PUT /users/{userId}/unblock`, `DELETE /urls/{urlId}`, `GET /analytics`

## Running Tests

```powershell
cd UrlShortner
python -m unittest discover -s tests -v
```
