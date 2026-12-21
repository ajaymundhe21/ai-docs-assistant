# Which Confluence spaces each team may read.
# Layer rule: services/ holds the logic and never imports FastAPI.

from app.db import connect


class UnknownTeam(Exception):
    def __init__(self, team: str):
        super().__init__(f"Unknown team: {team}")


def allowed_spaces(team: str) -> list[str]:
    with connect() as conn:
        row = conn.execute(
            "SELECT space_keys FROM teams WHERE name = %s", (team,)
        ).fetchone()
    if row is None:
        raise UnknownTeam(team)
    return row[0]
