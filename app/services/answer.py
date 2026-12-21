# Answers a question with Claude, using only the pages that search finds.
# Layer rule: services/ holds the logic and never imports FastAPI.

import html
import os
from collections.abc import Iterator
from functools import cache
from itertools import chain

import anthropic

from app.services import pages
from app.services.search import search

DEFAULT_MODEL = "claude-haiku-5-5"
MAX_TOKENS = 1024
PAGE_COUNT = 3
INSTRUCTION = (
    "Answer using only these pages from our team's Confluence. If the answer is not in "
    "them, say you couldn't find it in the docs. Keep it short and give the exact steps "
    "or commands from the page."
)


class NoPagesFound(Exception):
    def __init__(self):
        super().__init__("No page matches this question")


class EmptyAnswer(Exception):
    """The model returned no text, for example because it refused."""


@cache
def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic()  # reads ANTHROPIC_API_KEY


def answer(question: str, space_keys: list[str]) -> dict:
    sources, prompt = _prepare(question, space_keys)
    response = _client().messages.create(**_request(prompt))
    text = "".join(block.text for block in response.content if block.type == "text")
    if not text:
        raise EmptyAnswer(f"stop_reason={response.stop_reason}")
    return {
        "question": question,
        "answer": text,
        "sources": sources,
        "model": response.model,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "prompt_characters": len(prompt),
    }


def stream_answer(question: str, space_keys: list[str]) -> Iterator[str]:
    """Yield the answer as it arrives, then a last line with the sources."""
    sources, prompt = _prepare(question, space_keys)
    chunks = _stream(sources, prompt)
    # Wait for the first words here, so a failed model call raises before the HTTP
    # response has started and can still become an error status.
    return chain([next(chunks)], chunks)


def _stream(sources: list[dict], prompt: str) -> Iterator[str]:
    with _client().messages.stream(**_request(prompt)) as stream:
        yield from stream.text_stream
    yield "\n\nSources: " + ", ".join(source["title"] for source in sources) + "\n"


def _prepare(question: str, space_keys: list[str]) -> tuple[list[dict], str]:
    """Find pages in these spaces and build the message. Raises before any paid call."""
    hits = search(question, PAGE_COUNT, space_keys)
    if not hits:
        raise NoPagesFound()
    sources = [
        {key: hit[key] for key in ("page_id", "title", "space_key")} for hit in hits
    ]
    blocks = [
        f'<page id="{hit["page_id"]}" title="{html.escape(hit["title"])}">\n'
        f"{pages.get_page(hit['page_id'], space_keys)['body']}\n</page>"
        for hit in hits
    ]
    return sources, "\n\n".join([*blocks, INSTRUCTION, f"Question: {question}"])


def _request(prompt: str) -> dict:
    return {
        "model": os.environ.get("MODEL") or DEFAULT_MODEL,
        "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": prompt}],
    }
