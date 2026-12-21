# GET /search.
# Layer rule: api/ only handles HTTP: read the request, call a service, return a response model.

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.team import TeamSpaces
from app.schemas import SearchHit
from app.services import search as search_service

router = APIRouter()


@router.get("/search")
def search(
    space_keys: TeamSpaces,
    # The pattern rejects NUL characters, which Postgres text cannot hold.
    q: Annotated[str, Query(min_length=2, max_length=200, pattern=r"^[^\x00]*$")],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> list[SearchHit]:
    return [SearchHit(**hit) for hit in search_service.search(q, limit, space_keys)]
