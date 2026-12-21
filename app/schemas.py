# Pydantic request and response models.
# Layer rule: api/ routes return these models; no logic or SQL here.

from datetime import datetime

from pydantic import BaseModel, Field


class SyncIn(BaseModel):
    spaces: list[str]


class SyncOut(BaseModel):
    pages_per_space: dict[str, int]
    total_pages: int


class PageOut(BaseModel):
    id: int
    space_key: str
    title: str
    characters: int
    updated_at: datetime


class PageDetail(PageOut):
    body: str


class SearchHit(BaseModel):
    page_id: int
    space_key: str
    title: str
    snippet: str
    score: float


class QuestionIn(BaseModel):
    # The pattern rejects NUL characters, which Postgres text cannot hold.
    question: str = Field(min_length=3, max_length=500, pattern=r"^[^\x00]*$")


class Source(BaseModel):
    page_id: int
    title: str
    space_key: str


class AnswerOut(BaseModel):
    question: str
    answer: str
    sources: list[Source]
    model: str
    input_tokens: int
    output_tokens: int
    prompt_characters: int
