import pytest

from app.core.config import Settings


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("postgres://user:password@db/database", "postgresql+psycopg2://user:password@db/database"),
        ("postgresql+psycopg2://user:password@db/database", "postgresql+psycopg2://user:password@db/database"),
    ],
)
def test_database_url_accepts_railway_and_sqlalchemy_schemes(url, expected):
    settings = Settings(_env_file=None, DATABASE_URL=url)
    assert settings.DATABASE_URL == expected
