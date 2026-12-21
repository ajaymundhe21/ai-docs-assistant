# Reads the X-Team header and turns it into the spaces that team may read.
# Layer rule: api/ only handles HTTP: read the request, call a service, return a response model.

from typing import Annotated

from fastapi import Depends, Header, HTTPException

from app.services.access import UnknownTeam, allowed_spaces


# This header is a stand-in for real login: in production the team comes from the
# user's auth token, never from a header the client chooses.
def _team_spaces(x_team: Annotated[str, Header()]) -> list[str]:
    try:
        return allowed_spaces(x_team)
    except UnknownTeam as error:
        raise HTTPException(403, str(error)) from error


TeamSpaces = Annotated[list[str], Depends(_team_spaces)]
