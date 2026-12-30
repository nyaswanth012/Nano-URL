# NanoUrl — Full-Stack URL Shortener (Python / FastAPI + React)

A production-ready URL Shortener application with a **Python FastAPI** backend, **SQLAlchemy 2.0** database layer, **JWT authentication**, **async click analytics**, **Admin Console**, built-in **Jinja2 web UI**, and an optional **React 19 + Vite** frontend.

## Features

- **Public & Authenticated Shortening**: Create anonymous short links or sign in to manage, edit, search, paginate, and delete your links.
- **Custom Aliases & Expiration**: Optional custom slugs (3–50 chars) and future expiration timestamps.
- **Collision-Free Short Codes**: Cryptographically secure 6-character Base62 codes with retry logic and a thread-safe 64-bit Snowflake ID fallback.
- **Fast Redirects + Async Analytics**: HTTP `302 Found` redirects with non-blocking `BackgroundTasks` tracking click counts, browser, OS, device type, referrer, and client IP.
- **Security & Auth**: Bcrypt password hashing, short-lived HS256 JWT access tokens (15 min), rotating refresh tokens (7 days), and blocked-user enforcement.
- **Admin Console (`ROLE_ADMIN`)**: Paginated user list, block/unblock controls (admins cannot be blocked), force-delete any URL, and platform-wide browser/OS/device analytics.
- **Interactive API Docs**: Built-in Swagger UI (`/docs` and `/swagger-ui.html`), ReDoc (`/redoc`), and OpenAPI JSON (`/api-docs`).

## Project Structure

```
.
├── UrlShortner/                      # Python FastAPI backend + built-in web UI
│   ├── app/
│   │   ├── main.py                   # FastAPI entrypoint, CORS, Swagger, web UI
│   │   ├── config.py                 # Pydantic BaseSettings (.env config)
│   │   ├── database.py               # SQLAlchemy 2.0 engine & role seeding
│   │   ├── models.py                 # Role, User, RefreshToken, Url, Analytics
│   │   ├── schemas.py                # Pydantic v2 DTOs & response envelopes
│   │   ├── security.py               # bcrypt + HS256 JWT + RBAC guards
│   │   ├── exceptions.py             # Global JSON exception handlers
│   │   ├── routers/                  # auth, urls, redirect, admin routes
│   │   ├── services/                 # Business logic layer
│   │   ├── utils/                    # Base62, Snowflake ID, ShortCode, UserAgentParser
│   │   ├── templates/index.html      # Built-in NanoUrl web console
│   │   └── static/                   # CSS & JS for built-in web UI
│   ├── tests/                        # Unit & API integration tests (unittest)
│   ├── run.py                        # Local dev launcher
│   ├── requirements.txt
│   ├── .env.example
│   ├── Dockerfile
│   └── docker-compose.yml
├── frontend/                         # Optional React 19 + Vite UI
│   └── src/
└── UrlShortener_Project_Documentation.docx
```

## Quick Start

### 1. Run the Python Backend (includes built-in Web UI)

```bash
cd UrlShortner
pip install -r requirements.txt
python run.py
```

- **Web Console UI**: http://127.0.0.1:8080/
- **Swagger UI**: http://127.0.0.1:8080/docs
- **Health Check**: http://127.0.0.1:8080/health

> SQLite (`url_shortener.db`) is configured by default so it runs with zero external setup. Copy `UrlShortner/.env.example` to `UrlShortner/.env` to configure MySQL/PostgreSQL, JWT secret, custom port, or an initial admin account (`ADMIN_EMAIL` / `ADMIN_PASSWORD`).

### 2. Run the React Frontend (Optional)

```bash
cd frontend
npm install
npm run dev
```

- **React UI**: http://localhost:3000/ *(connects to the Python backend on port `8080`)*

### 3. Run with Docker Compose

```bash
cd UrlShortner
docker compose up --build
```

## API Endpoints

| Group | Method & Path | Access | Description |
|---|---|---|---|
| **Auth** | `POST /api/v1/auth/signup` | Public | Register user & return JWT + refresh token |
| **Auth** | `POST /api/v1/auth/login` | Public | Authenticate & rotate refresh token |
| **Auth** | `POST /api/v1/auth/refresh` | Public | Refresh expired access token |
| **URLs** | `POST /api/v1/urls/public` | Public | Create anonymous short URL |
| **URLs** | `POST /api/v1/urls` | Auth | Create user-owned short URL |
| **URLs** | `GET /api/v1/urls` | Auth | List user URLs (paginated & sortable) |
| **URLs** | `GET /api/v1/urls/search?keyword=...` | Auth | Search user URLs by long URL or code |
| **URLs** | `GET /api/v1/urls/{id}` | Auth | Get URL details (owner only) |
| **URLs** | `PUT /api/v1/urls/{id}` | Auth | Update target URL & expiration |
| **URLs** | `DELETE /api/v1/urls/{id}` | Auth | Delete URL & its analytics |
| **Redirect** | `GET /r/{shortCode}` | Public | `302` redirect + background analytics |
| **Admin** | `GET /api/v1/admin/users` | Admin | List all users (paginated) |
| **Admin** | `PUT /api/v1/admin/users/{userId}/block` | Admin | Block user account |
| **Admin** | `PUT /api/v1/admin/users/{userId}/unblock` | Admin | Unblock user account |
| **Admin** | `DELETE /api/v1/admin/urls/{urlId}` | Admin | Delete any short URL |
| **Admin** | `GET /api/v1/admin/analytics` | Admin | Global metrics & browser/OS/device stats |

## Running Tests

```bash
cd UrlShortner
python -m unittest discover -s tests -v
```
