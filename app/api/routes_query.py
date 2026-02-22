"""
Query API Routes

Handles query endpoints for the RAG system.
"""

from fastapi import APIRouter, HTTPException, Depends, status
from sse_starlette.sse import EventSourceResponse

from app.core.logging import get_logger
from app.services.query_service import query_service
from app.models.request_models import QueryRequest

logger = get_logger(__name__)

query_router = APIRouter(tags=["Query"])

@query_router.post("/query")
async def query(request: QueryRequest):
    """
    Process a query against the knowledge base.
    """
    try:
        if request.stream:
            return EventSourceResponse(
                query_service.process_query_stream(
                    question=request.question,
                    top_k=request.top_k
                )
            )
        
        # Non-streaming processing
        result = query_service.process_query(
            question=request.question,
            top_k=request.top_k
        )
        
        logger.info(f"Query processed: {request.question[:50]}...")
        return {
            "success": True,
            "answer": result["answer"],
            "sources": result["sources"],
            "confidence": result["confidence"]
        }
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@query_router.post("/search")
async def search(request: QueryRequest):
    """
    Search for relevant chunks without generating answer.
    """
    try:
        from app.rag.retriever import retriever
        chunks = retriever.retrieve(request.question, top_k=request.top_k or 5)
        
        return {
            "success": True,
            "chunks": chunks,
            "count": len(chunks)
        }
    except Exception as e:
        logger.error(f"Error searching: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
