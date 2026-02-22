"""
Metadata Store Module

SQLite-based metadata storage for documents.
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

from app.core.config import config
from app.core.logging import get_logger


logger = get_logger(__name__)


class MetadataStore:
    """SQLite metadata store for document information."""
    
    def __init__(self, db_path: str = None):
        """Initialize metadata store."""
        self.db_path = db_path or config.METADATA_DB_PATH
        self._ensure_db()
    
    def _ensure_db(self):
        """Ensure database and tables exist."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    file_size INTEGER,
                    chunk_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    metadata TEXT
                )
            """)
            conn.commit()
        
        logger.info(f"Metadata store initialized at {self.db_path}")
    
    def add_document(
        self,
        document_id: str,
        filename: str,
        file_type: str,
        file_size: int,
        chunk_count: int,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """
        Add a document to metadata store.
        
        Args:
            document_id: Unique document identifier
            filename: Original filename
            file_type: File extension/type
            file_size: File size in bytes
            chunk_count: Number of chunks created
            metadata: Additional metadata
        
        Returns:
            True if successful
        """
        try:
            now = datetime.utcnow().isoformat()
            metadata_json = json.dumps(metadata) if metadata else None
            
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO documents 
                    (document_id, filename, file_type, file_size, chunk_count, created_at, updated_at, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (document_id, filename, file_type, file_size, chunk_count, now, now, metadata_json))
                conn.commit()
            
            logger.info(f"Added document {document_id} to metadata store")
            return True
        except Exception as e:
            logger.error(f"Error adding document to metadata store: {str(e)}")
            return False
    
    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get document metadata.
        
        Args:
            document_id: Document identifier
        
        Returns:
            Document metadata or None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT * FROM documents WHERE document_id = ?
                """, (document_id,))
                row = cursor.fetchone()
            
            if row:
                doc = dict(row)
                if doc.get("metadata"):
                    doc["metadata"] = json.loads(doc["metadata"])
                return doc
            return None
        except Exception as e:
            logger.error(f"Error getting document: {str(e)}")
            return None
    
    def get_all_documents(self) -> List[Dict[str, Any]]:
        """
        Get all documents.
        
        Returns:
            List of all documents
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT * FROM documents ORDER BY created_at DESC
                """)
                rows = cursor.fetchall()
            
            documents = []
            for row in rows:
                doc = dict(row)
                if doc.get("metadata"):
                    doc["metadata"] = json.loads(doc["metadata"])
                documents.append(doc)
            
            return documents
        except Exception as e:
            logger.error(f"Error getting all documents: {str(e)}")
            return []
    
    def update_chunk_count(self, document_id: str, chunk_count: int) -> bool:
        """
        Update chunk count for a document.
        
        Args:
            document_id: Document identifier
            chunk_count: New chunk count
        
        Returns:
            True if successful
        """
        try:
            now = datetime.utcnow().isoformat()
            
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE documents 
                    SET chunk_count = ?, updated_at = ?
                    WHERE document_id = ?
                """, (chunk_count, now, document_id))
                conn.commit()
            
            return True
        except Exception as e:
            logger.error(f"Error updating chunk count: {str(e)}")
            return False
    
    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document.
        
        Args:
            document_id: Document identifier
        
        Returns:
            True if successful
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    DELETE FROM documents WHERE document_id = ?
                """, (document_id,))
                conn.commit()
            
            logger.info(f"Deleted document {document_id} from metadata store")
            return True
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            return False
    
    def get_document_count(self) -> int:
        """Get total number of documents."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM documents")
                count = cursor.fetchone()[0]
            return count
        except Exception as e:
            logger.error(f"Error getting document count: {str(e)}")
            return 0

    def check_health(self) -> bool:
        """Check if metadata store is healthy."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Metadata store health check failed: {str(e)}")
            return False


# Singleton instance
metadata_store = MetadataStore()
