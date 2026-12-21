# POST /sync.
# Layer rule: api/ only handles HTTP: read the request, call a service, return a response model.

import httpx
from fastapi import APIRouter, HTTPException

from app.schemas import SyncIn, SyncOut
from app.services.confluence import SpaceNotFound
from app.services.sync import sync_spaces

router = APIRouter()


@router.post("/sync")
def sync(request: SyncIn) -> SyncOut:
    try:
        counts = sync_spaces(request.spaces)
    except SpaceNotFound as error:
        raise HTTPException(404, str(error)) from error
    except httpx.HTTPError as error:
        raise HTTPException(502, "Confluence request failed") from error
    return SyncOut(pages_per_space=counts, total_pages=sum(counts.values()))
