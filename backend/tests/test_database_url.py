import pytest

from app.core.database import normalize_async_database_url


@pytest.mark.parametrize(
    ("database_url", "expected_url"),
    [
        (
            "postgres://user:pass@db.example/app",
            "postgresql+psycopg://user:pass@db.example/app",
        ),
        (
            "postgresql://user:pass@db.example/app",
            "postgresql+psycopg://user:pass@db.example/app",
        ),
        (
            "postgresql+asyncpg://user:pass@db.example/app",
            "postgresql+psycopg://user:pass@db.example/app",
        ),
        (
            "postgresql+psycopg://user:pass@db.example/app",
            "postgresql+psycopg://user:pass@db.example/app",
        ),
    ],
)
def test_normalize_async_database_url(database_url, expected_url):
    assert normalize_async_database_url(database_url) == expected_url
