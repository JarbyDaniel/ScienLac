import os
from urllib.parse import quote_plus


def database_url(default_db, url_env=None, db_env=None):
    """Build a PostgreSQL URL from environment variables.

    A full URL in ``<url_env>`` (for example ``CVLAC_DATABASE_URL``) takes
    precedence. Otherwise DB_HOST/DB_PORT/DB_USER/DB_PASSWORD are used, with
    the original local defaults as fallback.
    """
    if url_env:
        explicit = os.getenv(url_env)
        if explicit:
            return explicit

    db_name = os.getenv(db_env) if db_env else None
    if not db_name:
        db_name = default_db

    user = os.getenv("DB_USER") or os.getenv("POSTGRES_USER") or "postgres"
    password = os.getenv("DB_PASSWORD")
    if password is None:
        password = os.getenv("POSTGRES_PASSWORD", "admin")
    host = os.getenv("DB_HOST") or "localhost"
    port = os.getenv("DB_PORT") or "5432"

    return (
        f"postgresql+psycopg://{quote_plus(user)}:{quote_plus(password)}"
        f"@{host}:{port}/{db_name}"
    )
