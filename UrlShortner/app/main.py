from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.database import init_db
from app.exceptions import register_exception_handlers
from app.routers import admin, auth, redirect, urls

settings = get_settings()
BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and seed default roles on application startup."""
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "REST API documentation for the Production-Ready URL Shortener Service built with Python and FastAPI. "
        "Contains endpoints for URL management, analytics collection, user management, and JWT authentication."
    ),
    contact={"name": "Backend Engineering Team", "email": "support@urlshortener.com"},
    openapi_url="/api-docs",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS configuration for React/Vite frontend and local clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Cache-Control"],
    expose_headers=["Authorization"],
)

# Global exception handlers for standardized JSON error responses
register_exception_handlers(app)

# Static assets and Jinja2 templates for the built-in Python web UI
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# API Routers
app.include_router(auth.router)
app.include_router(urls.router)
app.include_router(redirect.router)
app.include_router(admin.router)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def serve_web_ui(request: Request):
    """Serve the built-in NanoUrl Python web console."""
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/swagger-ui.html", include_in_schema=False)
def swagger_ui_redirect():
    """Redirect /swagger-ui.html to FastAPI Swagger UI at /docs."""
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["Health"], summary="Health check")
def health_check():
    return {"status": "UP", "service": settings.app_name, "version": settings.app_version}
