# Full-text search over the pages table.
# Layer rule: services/ holds the logic and never imports FastAPI.

import re

from psycopg.rows import dict_row

from app.db import connect

# Postgres sees "roll back" as two words that do not match "rollback", so the question
# missed the page about rollbacks. Each two-word form is replaced by the one-word form.
SAME_WORDS = {
    "roll back": "rollback",
    "set up": "setup",
    "log in": "login",
}
_SAME_WORDS_PATTERN = re.compile(
    r"\b(" + "|".join(map(re.escape, SAME_WORDS)) + r")\b", re.IGNORECASE
)

# The words are joined with OR: people type whole questions, and a page rarely
# contains every word. The cast keeps hyphenated words whole; to_tsquery would split them
# again. Only the returned hits get a snippet, as ts_headline is slow.
SEARCH = """
    WITH question AS (
        SELECT replace(
            plainto_tsquery('english', %(text)s)::text, '&', '|'
        )::tsquery AS query
    ),
    hits AS (
        SELECT id, space_key, title, body, query, ts_rank(search, query) AS rank
        FROM pages, question
        WHERE search @@ query
          AND space_key = ANY(%(space_keys)s)
        ORDER BY rank DESC, id
        LIMIT %(limit)s
    )
    SELECT
        id AS page_id,
        space_key,
        title,
        ts_headline('english', body, query, 'MaxWords=25, MinWords=10') AS snippet,
        round(rank::numeric, 4)::float AS score
    FROM hits
    ORDER BY rank DESC, id
"""


def _normalise(text: str) -> str:
    return _SAME_WORDS_PATTERN.sub(lambda match: SAME_WORDS[match[0].lower()], text)


def search(text: str, limit: int, space_keys: list[str]) -> list[dict]:
    """Best matches in these spaces. A question with only stop words matches nothing."""
    params = {"text": _normalise(text), "limit": limit, "space_keys": space_keys}
    with connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(SEARCH, params).fetchall()
