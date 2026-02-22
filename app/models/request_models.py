"""
Request Models

Pydantic models for request validation.
"""

from typing import Optional
from pydantic import BaseModel, Field, validator


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    
    question: str = Field(
        ..., 
        min_length=1, 
        max_length=2000,
        description="User question to be answered"
    )
    
    top_k: Optional[int] = Field(
        default=None,
        ge=1,
        le=20,
        description="Number of top results to retrieve"
    )
    
    stream: bool = Field(
        default=False,
        description="Whether to stream the response"
    )
    
    @validator('question')
    def validate_question(cls, v: str) -> str:
        """Validate and clean question."""
        v = v.strip()
        if not v:
            raise ValueError("Question cannot be empty or whitespace only")
        return v


class DocumentUploadResponse(BaseModel):
    """Response model for document upload."""
    
    document_id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Original filename")
    chunk_count: int = Field(..., description="Number of chunks created")
    status: str = Field(..., description="Upload status")


class HealthResponse(BaseModel):
    """Response model for health check."""
    
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    services: dict = Field(..., description="Service statuses")


class ErrorResponse(BaseModel):
    """Response model for errors."""
    
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    status_code: int = Field(..., description="HTTP status code")
