# Postgres connection and schema.
# Layer rule: this is the only file that knows SQL connection details.

import os

import psycopg

SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS pages (
        id serial PRIMARY KEY,
        confluence_id text NOT NULL UNIQUE,
        space_key text NOT NULL,
        title text NOT NULL,
        body text NOT NULL,
        updated_at timestamptz NOT NULL DEFAULT now(),
        search tsvector GENERATED ALWAYS AS (
            setweight(to_tsvector('english', title), 'A') ||
            setweight(to_tsvector('english', body), 'B')
        ) STORED
    )
    """,
    "CREATE INDEX IF NOT EXISTS pages_search_idx ON pages USING gin (search)",
    """
    CREATE TABLE IF NOT EXISTS teams (
        name text PRIMARY KEY,
        space_keys text[] NOT NULL
    )
    """,
    # DO NOTHING keeps any later edits to a team's spaces across restarts.
    """
    INSERT INTO teams (name, space_keys)
    VALUES ('platform', '{Platform}'), ('payment', '{Payment}')
    ON CONFLICT (name) DO NOTHING
    """,
)


def connect() -> psycopg.Connection:
    """Open a connection. Used as a context manager, it commits and closes on exit."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        # Without this, psycopg would silently connect to the default database.
        raise RuntimeError("DATABASE_URL is not set. See .env.example.")
    return psycopg.connect(url)


def create_schema() -> None:
    """Create tables, index and seed teams in one transaction. Safe to run twice."""
    with connect() as conn:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(statement)
