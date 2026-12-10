
"""
FONAURIXIS MEGALODON
FALCON MASTER EDITION

Database connection and session management.
Supports PostgreSQL in production and SQLite locally.
"""

import os
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.engine import make_url


logger = logging.getLogger(__name__)


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./fonaurixis.db",
)


def normalize_database_url(url: str) -> str:
    """
    Normalize database URLs supplied by hosting providers.
    """

    parsed = make_url(url)

    if parsed.drivername == "postgres":
        parsed = parsed.set(drivername="postgresql+psycopg")

    elif parsed.drivername == "postgresql":
        parsed = parsed.set(drivername="postgresql+psycopg")

    return parsed.render_as_string(hide_password=False)


DATABASE_URL = normalize_database_url(DATABASE_URL)


# ============================================================
# DATABASE ENGINE
# ============================================================

is_sqlite = DATABASE_URL.startswith("sqlite")

engine_options = {
    "pool_pre_ping": True,
}

if is_sqlite:
    engine_options["connect_args"] = {
        "check_same_thread": False
    }

else:
    engine_options.update({
        "pool_size": 5,
        "max_overflow": 5,
        "pool_recycle": 1800,
    })


engine = create_engine(
    DATABASE_URL,
    **engine_options,
)


# ============================================================
# SESSION MANAGEMENT
# ============================================================

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


# ============================================================
# DECLARATIVE MODEL BASE
# ============================================================

Base = declarative_base()


# ============================================================
# DATABASE SESSION DEPENDENCY
# ============================================================

def get_db():
    """
    Provides a database session to application endpoints.
    Always closes the session after use.
    """

    db = SessionLocal()

    try:
        yield db

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# ============================================================
# DATABASE CONNECTIVITY CHECK
# ============================================================

def check_database_connection() -> bool:
    """
    Checks whether the database can accept a connection.
    Does not create or modify database tables.
    """

    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")

        return True

    except Exception:
        logger.exception("Database connectivity check failed.")
        return False


# ============================================================
# DATABASE SHUTDOWN
# ============================================================

def close_database():
    """
    Releases database connection resources.
    """

    engine.dispose()
    logger.info("Database connection pool closed.")
