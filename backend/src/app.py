"""FastAPI application factory."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

from src.api.router import router as api_router
from src.config.database import close_db, init_db
from src.config.redis import close_redis
from src.config.qdrant import init_qdrant_collections, close_qdrant_client
from src.config.settings import get_settings
from src.core.exceptions import AppException

settings = get_settings()
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan events."""
    # Startup
    logger.info("Starting application", environment=settings.app_env)
    
    # Initialize database (create tables if needed)
    # In production, use Alembic migrations instead
    if settings.is_development:
        await init_db()
    
    # Initialize Qdrant vector database collections
    try:
        await init_qdrant_collections()
        logger.info("Qdrant collections initialized")
    except Exception as e:
        logger.warning(
            "Failed to initialize Qdrant (will retry on first use)",
            error=str(e),
        )
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    await close_db()
    await close_redis()
    await close_qdrant_client()


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    
    app = FastAPI(
        title="MACP API",
        description="Multi-Agentic Company Platform API",
        version="0.1.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Register exception handlers
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.message,
                "error_code": exc.error_code,
                "details": exc.details,
            },
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.error(
            "Unhandled exception",
            error=str(exc),
            path=request.url.path,
            method=request.method,
        )
        
        if settings.debug:
            return JSONResponse(
                status_code=500,
                content={
                    "error": str(exc),
                    "error_code": "INTERNAL_ERROR",
                    "details": {"type": type(exc).__name__},
                },
            )
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "error_code": "INTERNAL_ERROR",
            },
        )
    
    # Include routers
    app.include_router(api_router)
    
    # Root endpoint
    @app.get("/")
    async def root():
        return {
            "name": settings.app_name,
            "version": "0.1.0",
            "docs": "/docs" if settings.debug else None,
        }
    
    return app
