from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.middleware import RequestIDMiddleware
from app.api.routes import health
from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.db.database import init_db

# Setup logging
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Event Scout API")
    await init_db()
    logger.info("Event Scout API started successfully")

    yield

    # Shutdown
    logger.info("Shutting down Event Scout API")


# Create FastAPI application
app = FastAPI(
    title="Event Scout API",
    description="API for discovering and tracking events using AI-powered search",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add Request ID middleware
app.add_middleware(RequestIDMiddleware)

# Include routers
app.include_router(health.router)


@app.get("/")
async def root():
    """Root endpoint that redirects to API documentation."""
    return RedirectResponse(url="/docs")
