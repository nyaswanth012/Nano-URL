from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _build_engine(database_url: str) -> Engine:
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )

    if database_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


settings = get_settings()
engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency providing a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables and seed default roles (and optional admin user)."""
    # Import models to ensure metadata is registered before create_all
    from app import models  # noqa: F401
    from app.security import hash_password

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        for role_name in (models.RoleName.ROLE_USER, models.RoleName.ROLE_ADMIN):
            existing = db.query(models.Role).filter(models.Role.name == role_name).first()
            if not existing:
                db.add(models.Role(name=role_name))
        db.commit()

        # Optional initial admin seeding via environment variables
        if settings.admin_email and settings.admin_password:
            existing_admin = (
                db.query(models.User)
                .filter(models.User.email == settings.admin_email.strip().lower())
                .first()
            )
            if not existing_admin:
                admin_role = (
                    db.query(models.Role)
                    .filter(models.Role.name == models.RoleName.ROLE_ADMIN)
                    .first()
                )
                user_role = (
                    db.query(models.Role)
                    .filter(models.Role.name == models.RoleName.ROLE_USER)
                    .first()
                )
                admin_user = models.User(
                    email=settings.admin_email.strip().lower(),
                    password=hash_password(settings.admin_password),
                    is_blocked=False,
                    roles=[r for r in (user_role, admin_role) if r is not None],
                )
                db.add(admin_user)
                db.commit()
