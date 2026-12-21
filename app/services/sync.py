# Copies Confluence pages into the pages table.
# Layer rule: services/ holds the logic and never imports FastAPI.

from app.db import connect
from app.services import confluence

# updated_at has a default only for inserts, so an update must set it.
UPSERT_PAGE = """
    INSERT INTO pages (confluence_id, space_key, title, body)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (confluence_id) DO UPDATE SET
        space_key = excluded.space_key,
        title = excluded.title,
        body = excluded.body,
        updated_at = now()
"""


def sync_space(space_key: str) -> int:
    """Upsert every page of the space. Returns how many pages it saw."""
    space_id = confluence.get_space_id(space_key)
    # Download everything first, so no transaction stays open during slow HTTP calls.
    rows = [
        (
            page["id"],
            space_key,
            page["title"],
            confluence.to_text(page["body"]["storage"]["value"]),
        )
        for page in confluence.list_pages(space_id)
    ]
    with connect() as conn, conn.cursor() as cursor:
        cursor.executemany(UPSERT_PAGE, rows)
    return len(rows)


def sync_spaces(space_keys: list[str]) -> dict[str, int]:
    """Sync several spaces. An unknown key raises before anything is written."""
    for space_key in space_keys:
        confluence.get_space_id(space_key)
    return {space_key: sync_space(space_key) for space_key in dict.fromkeys(space_keys)}
