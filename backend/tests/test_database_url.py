from sqlalchemy.engine import make_url

import database_url


def test_postgres_environment_builds_database_url_without_database_url(monkeypatch):
    # Do not load the project's real .env during this configuration-only test.
    monkeypatch.setattr(database_url, "load_dotenv", lambda *_args, **_kwargs: False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_DB", "test_database")
    monkeypatch.setenv("POSTGRES_USER", "test_user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test_password")
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PORT", "5544")

    url = make_url(database_url.get_database_url())

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db"
    assert url.port == 5544
    assert url.database == "test_database"


def test_postgres_fallback_percent_encodes_reserved_password_characters(monkeypatch):
    monkeypatch.setattr(database_url, "load_dotenv", lambda *_args, **_kwargs: False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_DB", "test_database")
    monkeypatch.setenv("POSTGRES_USER", "test_user")
    test_password = "test:@/%#password"
    monkeypatch.setenv("POSTGRES_PASSWORD", test_password)
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PORT", "5432")

    rendered_url = database_url.get_database_url()
    parsed_url = make_url(rendered_url)

    assert parsed_url.password == test_password
    assert "***" not in rendered_url
    assert all(encoded in rendered_url for encoded in ("%40", "%3A", "%2F", "%25", "%23"))
