"""Where the FastAPI app actually gets put together.

Loads config, sets up CORS, mounts the routers, and on startup makes sure the
upload directory and (in dev) the database tables exist. The routes
themselves live under app/api/ — this file just assembles them:

  POST /upload-document   upload a spec (PDF/DOCX/TXT) and extract its text
  POST /analyze           run the four-agent review on an uploaded document
  GET  /analysis/{id}     pull up one analysis and its findings
  GET  /analyses          analysis history, optionally scoped to a project
  GET  /projects          list/create projects
  GET  /health            is it up, and are the AI integrations configured
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analyses, documents, health, projects
from app.config import settings
from app.database import Base, engine

logging.basicConfig(level=logging.INFO if not settings.app_debug else logging.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """A couple of one-time checks before we start taking requests."""
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)

    if settings.app_env == "development":
        # Real schema changes go through Alembic (see backend/alembic/) — this
        # is just here so a fresh local checkout has working tables without
        # anyone needing to remember to run migrations first.
        Base.metadata.create_all(bind=engine)
        logger.info("Development mode: ensured database tables exist via metadata.create_all().")

    logger.info("%s starting up in '%s' mode.", settings.app_name, settings.app_env)
    yield
    logger.info("%s shutting down.", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="An AI Design Review Board that finds expensive software mistakes before development begins.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(analyses.router)
