"""
Company Knowledge RAG System - Main Application

Production-style FastAPI application entry point.
"""

import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import config
from app.core.logging import get_logger
from app.api.health import health_router
from app.api.routes_ingest import ingest_router
from app.api.routes_query import query_router

# Initialize logger
logger = get_logger(__name__)

def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        Configured FastAPI app
    """
    app = FastAPI(
        title="Company Knowledge RAG",
        description="Enterprise-grade RAG system with Gemini and ChromaDB",
        version="1.0.0"
    )
    
    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, specify actual origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Register routers
    app.include_router(health_router, prefix="/v1")
    app.include_router(ingest_router, prefix="/v1")
    app.include_router(query_router, prefix="/v1")
    
    # Serve static files from frontend directory
    frontend_dir = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
    
    @app.get("/", response_class=HTMLResponse)
    async def index():
        """Serve the main HTML page."""
        return FileResponse(os.path.join(frontend_dir, "index.html"))

    # Mount static files (css, js) - must be last
    app.mount("/", StaticFiles(directory=frontend_dir), name="static")

    logger.info("FastAPI application created successfully")
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    try:
        # Validate configuration
        config.validate()
        
        logger.info(f"Starting server on {config.APP_HOST}:{config.APP_PORT}")
        uvicorn.run(
            "app.main:app",
            host=config.APP_HOST,
            port=int(config.APP_PORT),
            reload=config.APP_DEBUG
        )
    except Exception as e:
        logger.error(f"Failed to start server: {str(e)}")
        print(f"\nERROR: {str(e)}")
        exit(1)
