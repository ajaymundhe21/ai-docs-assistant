# Reads stored pages, always limited to the given spaces.
# Layer rule: services/ holds the logic and never imports FastAPI.

from psycopg.rows import dict_row

from app.db import connect


def list_pages(space_keys: list[str]) -> list[dict]:
    with connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            """
            SELECT id, space_key, title, length(body) AS characters, updated_at
            FROM pages
            WHERE space_key = ANY(%s)
            ORDER BY space_key, title
            """,
            (space_keys,),
        ).fetchall()


def get_page(page_id: int, space_keys: list[str]) -> dict | None:
    """None if the page is missing or in another space: callers can't tell which."""
    with connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            """
            SELECT id, space_key, title, length(body) AS characters, updated_at, body
            FROM pages
            WHERE id = %s AND space_key = ANY(%s)
            """,
            (page_id, space_keys),
        ).fetchone()
