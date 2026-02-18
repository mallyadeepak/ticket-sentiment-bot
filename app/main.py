"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.db.database import init_db
from app.dimensions.registry import register_all_dimensions
from app.services.scheduler import scheduler_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting Stock Sentiment Analysis API...")
    init_db()
    register_all_dimensions()

    settings = get_settings()
    if settings.scheduler_enabled:
        scheduler_service.start()
        logger.info("Scheduler started")

    yield

    # Shutdown
    logger.info("Shutting down...")
    if scheduler_service.is_running():
        scheduler_service.stop()


settings = get_settings()

app = FastAPI(
    title="Stock Sentiment Analysis API",
    description="Analyze stock sentiment using multiple dimensions including news, technical indicators, and volume analysis.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api", tags=["analysis"])


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Stock Sentiment Analysis API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )
