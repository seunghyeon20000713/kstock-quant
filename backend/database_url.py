"""Shared database URL configuration for the application and Alembic."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL


def get_database_url() -> str:
    """Return DATABASE_URL or build it from the PostgreSQL environment fields."""
    if not os.getenv("DATABASE_URL"):
        load_dotenv(Path(__file__).resolve().parents[1] / ".env")

    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    postgres_db = os.getenv("POSTGRES_DB")
    postgres_user = os.getenv("POSTGRES_USER")
    postgres_password = os.getenv("POSTGRES_PASSWORD")
    postgres_host = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port = os.getenv("POSTGRES_PORT", "5432")
    if not all([postgres_db, postgres_user, postgres_password]):
        raise RuntimeError("DATABASE_URL 또는 PostgreSQL 접속 설정이 필요합니다.")

    try:
        port = int(postgres_port)
    except ValueError as error:
        raise RuntimeError("POSTGRES_PORT는 정수여야 합니다.") from error

    url = URL.create(
        drivername="postgresql+psycopg",
        username=postgres_user,
        password=postgres_password,
        host=postgres_host,
        port=port,
        database=postgres_db,
    )
    # ``str(URL)`` intentionally masks passwords as ``***``. Alembic's INI
    # configuration needs a real connection string, so render it explicitly;
    # SQLAlchemy percent-encodes reserved password characters safely.
    return url.render_as_string(hide_password=False)
