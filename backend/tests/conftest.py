import os
import sys
import tempfile
from pathlib import Path

import pytest


TEST_DATABASE_PATH = Path(tempfile.gettempdir()) / "kstock-quant-pytest.db"
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DATABASE_PATH}"
os.environ["DART_API_KEY"] = "test-placeholder"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-with-at-least-32-characters"
os.environ["AUTH_COOKIE_SECURE"] = "false"

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import engine
import auth_service
from models import Base
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher


# Keep test feedback fast while still exercising Argon2 hashing and verification.
auth_service.password_hasher = PasswordHash(
    (Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),)
)


@pytest.fixture(autouse=True)
def isolated_database():
    """Use an isolated SQLite file; never connect to the development database."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
