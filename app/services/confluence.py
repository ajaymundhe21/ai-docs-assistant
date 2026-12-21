# Confluence client: reads spaces and pages, and turns page bodies into plain text.
# Layer rule: services/ holds the logic and never imports FastAPI.

import html
import os
import re
from collections.abc import Iterator
from urllib.parse import parse_qs, urlsplit

import httpx
from bs4 import BeautifulSoup, NavigableString, Tag

PAGE_LIMIT = 50


class SpaceNotFound(Exception):
    def __init__(self, space_key: str):
        super().__init__(f"Confluence space not found: {space_key}")


def _client() -> httpx.Client:
    # Scoped tokens only work through the api.atlassian.com gateway, not the site URL.
    cloud_id = os.environ["CONFLUENCE_CLOUD_ID"]
    return httpx.Client(
        base_url=f"https://api.atlassian.com/ex/confluence/{cloud_id}/wiki/api/v2",
        auth=(os.environ["CONFLUENCE_EMAIL"], os.environ["CONFLUENCE_TOKEN"]),
        timeout=30,
    )


def get_space_id(space_key: str) -> str:
    with _client() as client:
        response = client.get("/spaces", params={"keys": space_key})
        response.raise_for_status()
    # Confluence ignores case here ("platform" finds "Platform"). Require the exact
    # key, because access control compares the stored space_key exactly.
    for space in response.json()["results"]:
        if space["key"] == space_key:
            return space["id"]
    raise SpaceNotFound(space_key)


def list_pages(space_id: str) -> Iterator[dict]:
    """Yield every page in the space, with its body in storage format."""
    params = {"body-format": "storage", "limit": PAGE_LIMIT}
    with _client() as client:
        while True:
            response = client.get(f"/spaces/{space_id}/pages", params=params)
            response.raise_for_status()
            data = response.json()
            yield from data["results"]

            next_link = data["_links"].get("next")
            if not next_link:
                return
            # The link is relative to the site, not the gateway, so reuse only its cursor.
            params["cursor"] = parse_qs(urlsplit(next_link).query)["cursor"][0]


BLOCKS = {
    "p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "table", "blockquote",
    "hr", "ac:structured-macro", "ac:rich-text-body", "ac:task-list", "ac:task",
}
CODE = {"pre", "ac:plain-text-body"}
# Macro settings and ids, which a reader of the page never sees.
HIDDEN = {"ac:adf-attribute", "ac:task-id", "ac:task-status", "style", "script"}


def to_text(storage_html: str) -> str:
    """Convert Confluence storage format (XHTML) to plain text."""
    # Code macros wrap code in CDATA, which an HTML parser can cut at the first ">".
    escaped = re.sub(
        r"<!\[CDATA\[(.*?)\]\]>",
        lambda match: html.escape(match[1]),
        storage_html,
        flags=re.DOTALL,
    )
    text = _render(BeautifulSoup(escaped, "html.parser"))
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _render(tag: Tag) -> str:
    text = ""
    for child in tag.children:
        if isinstance(child, Tag):
            text += _render_tag(child)
        elif type(child) is NavigableString:  # skips comments
            # Outside code, a line break in the source is only a space.
            piece = re.sub(r"\s+", " ", child)
            text += piece.lstrip() if text.endswith((" ", "\n")) else piece
    return text


def _render_tag(tag: Tag) -> str:
    name = tag.name
    if name in HIDDEN:
        return ""
    if name == "ac:parameter":
        # A title (status label, code block heading) is visible; the rest is settings.
        return _render(tag) + " " if tag.get("ac:name") == "title" else ""
    if name == "br":
        return "\n"
    if name in CODE:
        code = tag.get_text().strip("\n")
        return f"\n\n{code}\n\n"
    if name == "li":
        return f"\n{_list_marker(tag)} {_render(tag).strip(' \n')}"
    if name == "tr":
        cells = tag.find_all(["td", "th"], recursive=False)
        return "\n" + " | ".join(" ".join(_render(cell).split()) for cell in cells)
    if name in BLOCKS and not _is_inline_status(tag):
        return f"\n\n{_render(tag).strip(' ')}\n\n"
    return _render(tag)


def _is_inline_status(tag: Tag) -> bool:
    return tag.name == "ac:structured-macro" and tag.get("ac:name") == "status"


def _list_marker(item: Tag) -> str:
    """Number ordered steps, since runbooks refer to them ("go back to step 3")."""
    if item.parent is None or item.parent.name != "ol":
        return "-"
    start = int(item.parent.get("start", 1))
    return f"{start + len(item.find_previous_siblings('li'))}."
