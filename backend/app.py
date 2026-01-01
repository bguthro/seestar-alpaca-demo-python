import os
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import sys

# Add parent directory to path to import libs
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import Config, setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    logger.info("Starting SeeStar S50 Telescope Control Server")
    yield
    logger.info("Shutting down server")


def create_app():
    """Create and configure FastAPI application"""
    setup_logging()
    
    app = FastAPI(
        title="SeeStar S50 Telescope Control",
        description="REST API for controlling ZWO SeeStar S50 telescope via ASCOM Alpaca",
        version="1.0.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan
    )
    
    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=Config.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Configure TrustedHost middleware to allow off-box access
    from fastapi.middleware.trustedhost import TrustedHostMiddleware
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=Config.TRUSTED_HOSTS
    )
    
    return app


def main():
    """Entry point for development server"""
    import uvicorn
    
    app = create_app()
    
    uvicorn.run(
        "main:app",
        host=Config.HOST,
        port=Config.PORT,
        reload=Config.DEBUG,
        log_level=Config.LOG_LEVEL.lower()
    )


if __name__ == "__main__":
    main()
