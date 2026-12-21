# POST /questions and POST /questions/stream.
# Layer rule: api/ only handles HTTP: read the request, call a service, return a response model.

from collections.abc import Iterator
from contextlib import contextmanager

import anthropic
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.api.team import TeamSpaces
from app.schemas import AnswerOut, QuestionIn
from app.services.answer import EmptyAnswer, NoPagesFound, answer, stream_answer

router = APIRouter()


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except NoPagesFound as error:
        raise HTTPException(404, str(error)) from error
    except (anthropic.APIError, EmptyAnswer) as error:
        raise HTTPException(502, "The model could not answer") from error


@router.post("/questions")
def ask(request: QuestionIn, space_keys: TeamSpaces) -> AnswerOut:
    with _http_errors():
        return AnswerOut(**answer(request.question, space_keys))


@router.post("/questions/stream")
def ask_stream(request: QuestionIn, space_keys: TeamSpaces) -> StreamingResponse:
    with _http_errors():
        chunks = stream_answer(request.question, space_keys)
    return StreamingResponse(chunks, media_type="text/plain")
