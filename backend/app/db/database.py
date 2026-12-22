import sqlite3
from contextlib import closing
from pathlib import Path

from app.core.config import PROJECT_ROOT, settings
from app.db.schema import create_tables


def get_database_path() -> Path:
    database_url = settings.DATABASE_URL

    if not database_url.startswith("sqlite:///"):
        raise ValueError("Only SQLite is supported in Phase 1.")

    raw_path = database_url.removeprefix("sqlite:///")
    path = Path(raw_path)

    if not path.is_absolute():
        # Relative database paths are resolved from the backend directory.
        path = PROJECT_ROOT / "backend" / path

    return path.resolve()


def get_db_connection() -> sqlite3.Connection:
    database_path = get_database_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def check_database_connection() -> bool:
    try:
        with closing(get_db_connection()) as connection:
            connection.execute("SELECT 1")
        return True
    except (sqlite3.Error, OSError, ValueError):
        return False


def initialize_database() -> None:
    with closing(get_db_connection()) as connection:
        create_tables(connection)
