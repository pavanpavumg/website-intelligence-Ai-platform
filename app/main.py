import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from loguru import logger

from app.api.v1.router import api_router
from app.config import settings
from app.services.storage import storage


def _check_provider_keys():
    provider = settings.AI_PROVIDER.lower()
    if provider == "gemini":
        key = (
            settings.GEMINI_API_KEY.get_secret_value()
            if hasattr(settings.GEMINI_API_KEY, "get_secret_value")
            else settings.GEMINI_API_KEY
        )
        if not key:
            logger.warning(
                "GEMINI_API_KEY is not configured but required for the active 'gemini' provider."
            )
    elif provider == "openai":
        key = (
            settings.OPENAI_API_KEY.get_secret_value()
            if hasattr(settings.OPENAI_API_KEY, "get_secret_value")
            else settings.OPENAI_API_KEY
        )
        if not key:
            logger.warning(
                "OPENAI_API_KEY is not configured but required for the active 'openai' provider."
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup
    """
    logger.info("Starting Website Intelligence Platform")
    _check_provider_keys()
    storage.initialize()
    yield
    """
    Shutdown
    """
    logger.info("Stopping Website Intelligence Platform")


# Initialize FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.responses import RedirectResponse

# Include v1 API router
app.include_router(
    api_router,
    prefix="/api/v1",
)


@app.get("/", include_in_schema=False)
async def root_redirect():
    return RedirectResponse(url="/docs")


def main():
    logger.info("Running local development web server...")
    # Start local uvicorn server on port 8000
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.warning("Execution interrupted by user.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
