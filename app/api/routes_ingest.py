"""
Ingest API Routes

Handles document upload and ingestion endpoints.
"""

import os
from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from app.core.logging import get_logger
from app.services.ingestion_service import ingestion_service

logger = get_logger(__name__)

ingest_router = APIRouter(tags=["Ingest"])

@ingest_router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and ingest a document.
    
    Returns:
        JSON response with document ID and status
    """
    try:
        # Get file info
        filename = file.filename
        file_type = os.path.splitext(filename)[1].lower()
        
        # Validate file type
        allowed_types = [".pdf", ".txt", ".text", ".docx", ".md"]
        if file_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type {file_type} not supported. Allowed types: {allowed_types}"
            )
        
        # Read file content
        file_content = await file.read()
        
        # Check file size (max 50MB)
        if len(file_content) > 50 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File too large. Maximum size is 50MB"
            )
        
        # Ingest document
        result = ingestion_service.ingest_document(
            file_content=file_content,
            filename=filename,
            file_type=file_type
        )
        
        logger.info(f"Document uploaded successfully: {filename}")
        return result
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading document: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@ingest_router.get("/documents")
async def list_documents():
    """
    List all ingested documents.
    """
    try:
        documents = ingestion_service.list_documents()
        return {
            "success": True,
            "documents": documents,
            "count": len(documents)
        }
    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@ingest_router.get("/documents/{document_id}")
async def get_document(document_id: str):
    """
    Get document information.
    """
    try:
        document = ingestion_service.get_document_info(document_id)
        if not document:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        return {
            "success": True,
            "document": document
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting document: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@ingest_router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """
    Delete a document.
    """
    try:
        success = ingestion_service.delete_document(document_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        return {
            "success": True,
            "message": "Document deleted successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
