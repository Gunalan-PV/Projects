"""
Main FastAPI application for resume parser.
Provides REST API endpoints for resume processing and retrieval.
"""

import logging
import sys
from contextlib import asynccontextmanager
from typing import AsyncGenerator

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
except ImportError:
    FastAPI = None
    HTTPException = None
    CORSMiddleware = None
    JSONResponse = None

from app.api.routes import router
from app.config import get_settings, setup_directories, validate_configuration
from app.models import ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan handler.
    Handles startup and shutdown events.
    """
    # Startup
    logger = logging.getLogger(__name__)
    logger.info("Starting Resume Parser API...")

    try:
        # Validate configuration
        validate_configuration()
        logger.info("Configuration validated successfully")

        # Setup directories
        setup_directories()
        logger.info("Directories created successfully")

        # Additional startup tasks can be added here
        # e.g., database connections, cache initialization, etc.

        logger.info("Resume Parser API started successfully")

    except Exception as e:
        logger.error(f"Startup failed: {str(e)}")
        sys.exit(1)

    yield

    # Shutdown
    logger.info("Shutting down Resume Parser API...")
    # Cleanup tasks can be added here


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        FastAPI: Configured application instance
    """
    if FastAPI is None:
        raise ImportError("FastAPI not installed. Please install with: pip install fastapi")

    settings = get_settings()

    # Create FastAPI app
    app = FastAPI(
        title="Resume Parser API",
        description="A REST API for parsing and extracting structured data from resumes using LLM",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routes
    app.include_router(router)

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        """Handle unexpected exceptions."""
        logger = logging.getLogger(__name__)
        logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)

        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                success=False,
                error="internal_server_error",
                message="An unexpected error occurred",
                details={"type": type(exc).__name__} if settings.debug else None
            ).model_dump()
        )

    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "resume-parser-api",
            "version": "1.0.0"
        }

    # Root endpoint
    @app.get("/")
    async def root():
        """Root endpoint with API information."""
        return {
            "message": "Resume Parser API",
            "version": "1.0.0",
            "description": "Upload and parse resumes to extract structured data",
            "docs": "/docs",
            "health": "/health"
        }

    return app


def setup_logging() -> None:
    """Configure application logging."""
    settings = get_settings()

    # Create logs directory if it doesn't exist
    import os
    log_dir = os.path.dirname(settings.log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Configure logging
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Root logger configuration
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper()),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(settings.log_file) if settings.log_file else logging.NullHandler()
        ]
    )

    # Set specific logger levels
    loggers_config = {
        "uvicorn": logging.INFO,
        "uvicorn.access": logging.INFO,
        "fastapi": logging.INFO,
        "app": getattr(logging, settings.log_level.upper())
    }

    for logger_name, level in loggers_config.items():
        logging.getLogger(logger_name).setLevel(level)


# Create the app instance
app = create_app()


if __name__ == "__main__":
    # This section runs when the script is executed directly
    setup_logging()

    try:
        import uvicorn
    except ImportError:
        print("uvicorn not installed. Please install with: pip install uvicorn")
        sys.exit(1)

    settings = get_settings()

    uvicorn.run(
        "app.main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        timeout_keep_alive=120,  # Keep connections alive longer
        timeout_graceful_shutdown=30,  # Graceful shutdown timeout
        limit_max_requests=1000,  # Prevent memory leaks
        access_log=True
    )
