"""
Ingestion Service Module

Handles document ingestion pipeline: extract, chunk, embed, store.
"""

import uuid
import io
from typing import Dict, Any, Optional

from pypdf import PdfReader
from pypdf.errors import FileNotDecryptedError

from app.core.config import config
from app.core.logging import get_logger
from app.db.vector_store import vector_store
from app.db.metadata_store import metadata_store
from app.rag.chunking import text_chunker
from app.rag.embedding_service import embedding_service


logger = get_logger(__name__)


class IngestionService:
    """Service for document ingestion."""
    
    def __init__(self):
        """Initialize ingestion service."""
        logger.info("Ingestion service initialized")
    
    def ingest_document(
        self,
        file_content: bytes,
        filename: str,
        file_type: str
    ) -> Dict[str, Any]:
        """
        Ingest a document into the RAG system.
        
        Args:
            file_content: Raw file content
            filename: Original filename
            file_type: File extension/type
        
        Returns:
            Ingestion result with document ID and chunk count
        """
        try:
            # Generate document ID
            document_id = str(uuid.uuid4())
            
            # Extract text from file
            text = self._extract_text(file_content, file_type)
            
            if not text or not text.strip():
                raise ValueError("No text could be extracted from the document")
            
            logger.info(f"Extracted {len(text)} characters from {filename}")
            
            # Chunk text
            chunks = text_chunker.chunk_text(
                text,
                metadata={"document_name": filename}
            )
            
            if not chunks:
                raise ValueError("No chunks created from document")
            
            logger.info(f"Created {len(chunks)} chunks from {filename}")
            
            # Generate embeddings
            chunk_texts = [chunk["text"] for chunk in chunks]
            embeddings = embedding_service.embed_texts(chunk_texts)
            
            logger.info(f"Generated {len(embeddings)} embeddings")
            
            # Prepare metadata
            metadata = [
                {
                    "document_name": filename,
                    "file_type": file_type
                }
                for _ in chunks
            ]
            
            # Store in vector DB
            chunk_ids = vector_store.add_chunks(
                document_id=document_id,
                chunks=chunk_texts,
                embeddings=embeddings,
                metadata=metadata
            )
            
            # Store metadata
            file_size = len(file_content)
            metadata_store.add_document(
                document_id=document_id,
                filename=filename,
                file_type=file_type,
                file_size=file_size,
                chunk_count=len(chunks),
                metadata={"original_filename": filename}
            )
            
            logger.info(f"Successfully ingested document {document_id}")
            
            return {
                "success": True,
                "document_id": document_id,
                "filename": filename,
                "chunk_count": len(chunks),
                "message": f"Successfully ingested {filename} with {len(chunks)} chunks"
            }
            
        except Exception as e:
            logger.error(f"Error ingesting document: {str(e)}")
            raise
    
    def _extract_text(self, file_content: bytes, file_type: str) -> str:
        """
        Extract text from file content.
        
        Args:
            file_content: Raw file bytes
            file_type: File extension
        
        Returns:
            Extracted text
        """
        file_type = file_type.lower()
        
        if file_type == ".pdf":
            return self._extract_pdf(file_content)
        elif file_type == ".docx":
            return self._extract_docx(file_content)
        elif file_type in [".txt", ".text", ".md"]:
            return file_content.decode("utf-8")
        else:
            # Try to decode as text
            try:
                return file_content.decode("utf-8")
            except UnicodeDecodeError:
                # Try with different encoding
                return file_content.decode("latin-1")

    def _extract_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX."""
        from docx import Document
        doc = Document(io.BytesIO(file_content))
        return "\n".join([paragraph.text for paragraph in doc.paragraphs])
    
    def _extract_pdf(self, file_content: bytes) -> str:
        """
        Extract text from PDF.
        
        Args:
            file_content: PDF file bytes
        
        Returns:
            Extracted text
        """
        try:
            pdf_file = io.BytesIO(file_content)
            reader = PdfReader(pdf_file)

            text_parts = []
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    text_parts.append(text)
                logger.debug(f"Extracted text from page {page_num + 1}")

            return "\n\n".join(text_parts)

        except FileNotDecryptedError:
            msg = "PDF is encrypted. Provide a decrypted PDF or supply the password."
            logger.error(f"Error extracting PDF: {msg}")
            raise ValueError(msg)
        except Exception as e:
            logger.error(f"Error extracting PDF: {str(e)}")
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
    
    def get_document_info(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get document information.
        
        Args:
            document_id: Document identifier
        
        Returns:
            Document metadata
        """
        return metadata_store.get_document(document_id)
    
    def list_documents(self) -> list:
        """
        List all Returns:
            List documents.
        
        of documents
        """
        return metadata_store.get_all_documents()
    
    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document and its chunks.
        
        Args:
            document_id: Document identifier
        
        Returns:
            True if successful
        """
        try:
            # Delete from vector store
            vector_store.delete_document(document_id)
            
            # Delete metadata
            metadata_store.delete_document(document_id)
            
            logger.info(f"Deleted document {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            return False


# Singleton instance
ingestion_service = IngestionService()
