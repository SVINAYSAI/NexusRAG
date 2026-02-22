"""
Response Models

Pydantic models for API responses.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class Source(BaseModel):
    """Source document information."""
    
    document_name: str = Field(..., description="Name of the source document")
    chunk_text: str = Field(..., description="Relevant text chunk")
    similarity: float = Field(..., description="Similarity score", ge=0.0, le=1.0)
    chunk_id: Optional[str] = Field(None, description="Chunk identifier")


class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    
    answer: str = Field(..., description="Generated answer from RAG system")
    sources: List[Source] = Field(default_factory=list, description="Source documents used")
    confidence: float = Field(..., description="Confidence score", ge=0.0, le=1.0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "answer": "Based on the provided documents...",
                "sources": [
                    {
                        "document_name": "policy.pdf",
                        "chunk_text": "...relevant text...",
                        "similarity": 0.85
                    }
                ],
                "confidence": 0.82
            }
        }


class DocumentIngestResponse(BaseModel):
    """Response model for document ingestion."""
    
    success: bool = Field(..., description="Whether ingestion was successful")
    document_id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Original filename")
    chunk_count: int = Field(..., description="Number of chunks created")
    message: str = Field(..., description="Description of result")
