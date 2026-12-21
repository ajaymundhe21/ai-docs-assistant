# Docs Assistant

A FastAPI app that answers questions from our team's Confluence pages and names
the page it used as the source.

Current state: Confluence pages are synced into Postgres and can be read and
searched, and Claude answers questions from them.

## Run

Needs Python 3.12+ and a running Postgres (12+).

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
createdb docs_assistant2          # once, if it does not exist
cp .env.example .env              # then fill in the values
uvicorn app.main:app
```

The app loads `.env` on startup. Variables that are already exported win over it.
Tables are created on startup, and restarting is safe.

## Access

`/pages`, `/search` and `/questions` need an `X-Team` header (e.g. `platform`), and
return only pages from the spaces listed for that team in the `teams` table. An
unknown team gets 403. The header is a stand-in for real login: in production the team
must come from the user's auth token. `POST /sync` has no access check yet.

## Endpoints

- `POST /sync` with `{"spaces": ["Platform", "Payment"]}` copies those spaces into
  the `pages` table. Space keys are case-sensitive. Running it again updates pages
  in place; it does not remove pages that were deleted in Confluence.
- `GET /pages` lists the stored pages without their bodies.
- `GET /pages/{id}` returns one page with its body as plain text.
- `GET /search?q=...&limit=5` returns the best matching pages with a snippet and a
  score. A page needs only some of the words.
- `POST /questions` with `{"question": "..."}` sends the three best pages to Claude and
  returns its answer, the sources, and the token counts. If no page matches, it
  returns 404 without calling the model.
- `POST /questions/stream` takes the same input and streams the answer as plain text,
  ending with a `Sources:` line.

`MODEL` in `.env` picks the Claude model; the default is `claude-haiku-5-5`.

## Layers

- `app/api/` only handles HTTP: read the request, call a service, return a response model.
- `app/services/` holds the logic and never imports FastAPI.
- `app/db.py` is the only file that knows SQL connection details.
