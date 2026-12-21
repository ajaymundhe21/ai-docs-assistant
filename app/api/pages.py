# GET /pages and GET /pages/{id}.
# Layer rule: api/ only handles HTTP: read the request, call a service, return a response model.

from fastapi import APIRouter, HTTPException

from app.api.team import TeamSpaces
from app.schemas import PageDetail, PageOut
from app.services import pages

router = APIRouter()


@router.get("/pages")
def list_pages(space_keys: TeamSpaces) -> list[PageOut]:
    return [PageOut(**page) for page in pages.list_pages(space_keys)]


@router.get("/pages/{page_id}")
def get_page(page_id: int, space_keys: TeamSpaces) -> PageDetail:
    page = pages.get_page(page_id, space_keys)
    if page is None:
        # Also for another team's page: a 403 would reveal that it exists.
        raise HTTPException(404, f"Page not found: {page_id}")
    return PageDetail(**page)
