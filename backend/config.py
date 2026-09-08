import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL

env_path = Path(__file__).resolve().parents[1] / ".env"
if not os.getenv("DATABASE_URL"):
    load_dotenv(env_path)

DART_API_KEY = os.getenv("DART_API_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")

POSTGRES_DB = os.getenv("POSTGRES_DB")
POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")

DEFAULT_UNIVERSE_SIZE = 20
MAX_UNIVERSE_SIZE = 100


def get_universe_size() -> int:
    raw_value = os.getenv("UNIVERSE_SIZE")
    if raw_value is None or not raw_value.strip():
        return DEFAULT_UNIVERSE_SIZE

    try:
        universe_size = int(raw_value)
    except ValueError as error:
        raise RuntimeError("UNIVERSE_SIZE는 1~100 사이의 정수여야 합니다.") from error

    if not 1 <= universe_size <= MAX_UNIVERSE_SIZE:
        raise RuntimeError("UNIVERSE_SIZE는 1~100 사이여야 합니다.")

    return universe_size

if not DART_API_KEY:
    raise RuntimeError("DART_API_KEY가 .env 파일에 없습니다.")

if not DATABASE_URL and not all([POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD]):
    raise RuntimeError("PostgreSQL 설정이 .env 파일에 없습니다.")

if not DATABASE_URL:
    DATABASE_URL = URL.create(
        drivername="postgresql+psycopg",
        username=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        host=POSTGRES_HOST,
        port=5432,
        database=POSTGRES_DB,
    )
