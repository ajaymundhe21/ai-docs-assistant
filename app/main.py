# Creates the FastAPI app: loads .env, creates the schema on startup, adds the routes.
# Layers: api/ handles HTTP only, services/ holds the logic and never imports
# FastAPI, db.py is the only file that knows SQL connection details.

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI

from app.api import pages, questions, search, sync
from app.db import create_schema


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()  # variables that are already exported win over .env
    create_schema()
    yield


app = FastAPI(title="Docs Assistant", lifespan=lifespan)
app.include_router(sync.router)
app.include_router(pages.router)
app.include_router(search.router)
app.include_router(questions.router)
