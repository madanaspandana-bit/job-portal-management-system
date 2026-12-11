"""MySQL database connection and query execution helpers."""

from contextlib import contextmanager
from pathlib import Path
import mysql.connector
from mysql.connector import Error as MySQLError
from flask import current_app


class DatabaseError(Exception):
    """Raised when a database operation fails."""


def _connection_kwargs(include_database: bool = True) -> dict:
    """Build mysql-connector-python parameters from active Flask config."""
    cfg = current_app.config
    params = {
        "host": cfg["DB_HOST"],
        "port": int(cfg["DB_PORT"]),
        "user": cfg["DB_USER"],
        "password": cfg["DB_PASSWORD"],
        "charset": "utf8mb4",
        "use_pure": True,
        "autocommit": False,
        "connection_timeout": 5,
    }
    if include_database:
        params["database"] = cfg["DB_NAME"]
    return params


@contextmanager
def get_db_connection(include_database: bool = True):
    """Yield a managed MySQL connection with automatic commit/rollback."""
    conn = None
    try:
        conn = mysql.connector.connect(**_connection_kwargs(include_database=include_database))
        yield conn
        conn.commit()
    except MySQLError as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(str(exc)) from exc
    finally:
        if conn is not None and conn.is_connected():
            conn.close()


def fetch_one(query: str, params: tuple = ()):
    """Execute a SELECT query and return a single row dict or None."""
    with get_db_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params)
            return cursor.fetchone()
        finally:
            cursor.close()


def fetch_all(query: str, params: tuple = ()):
    """Execute a SELECT query and return a list of row dicts."""
    with get_db_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params)
            return cursor.fetchall()
        finally:
            cursor.close()


def execute_query(query: str, params: tuple = ()) -> int:
    """Execute an INSERT/UPDATE/DELETE query and return lastrowid or rowcount."""
    with get_db_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params)
            return cursor.lastrowid or cursor.rowcount
        finally:
            cursor.close()


def init_database(schema_path: Path | None = None) -> None:
    """Initialize the MySQL database and tables from schema.sql."""
    path = schema_path or (Path(__file__).resolve().parent / "schema.sql")
    sql_text = path.read_text(encoding="utf-8")
    db_name = current_app.config["DB_NAME"]

    statements = [
        stmt.strip()
        for stmt in sql_text.split(";")
        if stmt.strip() and not stmt.strip().startswith("--")
    ]

    with get_db_connection(include_database=False) as conn:
        cursor = conn.cursor()
        try:
            for stmt in statements:
                if stmt.upper().startswith("CREATE DATABASE"):
                    stmt = (
                        f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                    )
                elif stmt.upper().startswith("USE "):
                    stmt = f"USE `{db_name}`"
                cursor.execute(stmt)
        finally:
            cursor.close()
