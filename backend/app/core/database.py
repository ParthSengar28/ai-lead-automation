from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

_is_sqlite = "sqlite" in settings.DATABASE_URL

# Force psycopg2 driver for PostgreSQL URLs
# Supabase gives postgresql:// but SQLAlchemy 2.x defaults to psycopg3
# We only have psycopg2-binary installed, so rewrite the scheme
def _get_db_url():
    url = settings.DATABASE_URL
    if url.startswith("postgresql://") or url.startswith("postgres://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    return url

DB_URL = _get_db_url()

if _is_sqlite:
    engine = create_engine(
        DB_URL,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        DB_URL,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
