"""
Health Check API

Service health monitoring endpoint.
"""

from fastapi import APIRouter, HTTPException
from app.core.logging import get_logger

logger = get_logger(__name__)

health_router = APIRouter(tags=["Health"])

@health_router.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        JSON response with service status
    """
    try:
        # Check vector store
        from app.db.vector_store import vector_store
        vector_store_health = vector_store.check_health()
        
        # Check metadata store
        from app.db.metadata_store import metadata_store
        metadata_store_health = metadata_store.check_health()
        
        # Overall health status
        is_healthy = vector_store_health and metadata_store_health
        
        return {
            "success": True,
            "status": "healthy" if is_healthy else "degraded",
            "services": {
                "vector_store": "healthy" if vector_store_health else "unhealthy",
                "metadata_store": "healthy" if metadata_store_health else "unhealthy"
            }
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=503, detail=str(e))


@health_router.get("/ready")
async def readiness_check():
    """
    Readiness check endpoint.
    
    Returns:
        JSON response indicating if service is ready
    """
    return {
        "success": True,
        "ready": True
    }
