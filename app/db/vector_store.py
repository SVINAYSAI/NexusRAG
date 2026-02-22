"""
Vector Store Module

ChromaDB-based vector storage for document embeddings.
"""

import uuid
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings

from app.core.config import config
from app.core.logging import get_logger


logger = get_logger(__name__)


class VectorStore:
    """ChromaDB vector store manager."""
    
    def __init__(self):
        """Initialize ChromaDB client."""
        self.client = chromadb.PersistentClient(
            path=config.CHROMA_PERSIST_DIRECTORY,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        self.collection_name = "document_chunks"
        self._collection = None
    
    @property
    def collection(self):
        """Get or create the collection."""
        if self._collection is None:
            try:
                self._collection = self.client.get_collection(name=self.collection_name)
                logger.info(f"Retrieved existing collection: {self.collection_name}")
            except Exception:
                self._collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Document chunks with embeddings"}
                )
                logger.info(f"Created new collection: {self.collection_name}")
        return self._collection
    
    def add_chunks(
        self,
        document_id: str,
        chunks: List[str],
        embeddings: List[List[float]],
        metadata: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Add document chunks to the vector store.
        
        Args:
            document_id: Document identifier
            chunks: List of text chunks
            embeddings: List of embedding vectors
            metadata: Metadata for each chunk
        
        Returns:
            List of chunk IDs added to index
        """
        try:
            # Generate unique chunk IDs
            chunk_ids = [f"{document_id}_{uuid.uuid4().hex[:8]}" for _ in range(len(chunks))]
            
            # Update metadata with doc ID
            enhanced_metadata = []
            for idx, mdata in enumerate(metadata):
                mdata_copy = mdata.copy()
                mdata_copy["document_id"] = document_id
                mdata_copy["chunk_index"] = idx
                enhanced_metadata.append(mdata_copy)
            
            # Add to ChromaDB
            self.collection.add(
                ids=chunk_ids,
                embeddings=embeddings,
                documents=chunks,
                metadatas=enhanced_metadata
            )
            
            logger.info(f"Added {len(chunks)} chunks for document {document_id}")
            return chunk_ids
            
        except Exception as e:
            logger.error(f"Error adding chunks: {str(e)}")
            raise
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = config.TOP_K_RESULTS,
        threshold: float = config.SIMILARITY_THRESHOLD
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to retrieve
            threshold: Similarity threshold filter
        
        Returns:
            List of relevant chunks with metadata
        """
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            
            # Format results
            formatted_results = []
            if results and results.get("documents"):
                for i in range(len(results["documents"][0])):
                    chunk_text = results["documents"][0][i]
                    metadata = results["metadatas"][0][i] if results.get("metadatas") else {}
                    distance = results["distances"][0][i] if results.get("distances") else 1.0
                    
                    # Convert distance to similarity (1 - distance for cosine)
                    similarity = 1.0 - distance
                    
                    # Apply threshold
                    if similarity >= threshold:
                        formatted_results.append({
                            "chunk_text": chunk_text,
                            "metadata": metadata,
                            "similarity": similarity,
                            "chunk_id": results["ids"][0][i]
                        })
            
            logger.info(f"Found {len(formatted_results)} relevant chunks")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching: {str(e)}")
            return []
    
    def get_all_documents(self) -> List[str]:
        """Get all unique document IDs."""
        try:
            results = self.collection.get()
            doc_ids = set()
            if results and results.get("metadatas"):
                for metadata in results["metadatas"]:
                    if "document_id" in metadata:
                        doc_ids.add(metadata["document_id"])
            return list(doc_ids)
        except Exception as e:
            logger.error(f"Error getting documents: {str(e)}")
            return []
    
    def delete_document(self, document_id: str) -> bool:
        """Delete all chunks for a document."""
        try:
            # Get all IDs for this document
            results = self.collection.get()
            ids_to_delete = []
            
            if results and results.get("metadatas"):
                for i, metadata in enumerate(results["metadatas"]):
                    if metadata.get("document_id") == document_id:
                        ids_to_delete.append(results["ids"][i])
            
            if ids_to_delete:
                self.collection.delete(ids=ids_to_delete)
                logger.info(f"Deleted {len(ids_to_delete)} chunks for document {document_id}")
            
            return True
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            return False
    
    def check_health(self) -> bool:
        """Check if vector store is healthy."""
        try:
            self.client.heartbeat()
            return True
        except Exception as e:
            logger.error(f"Vector store health check failed: {str(e)}")
            return False

    def reset(self):
        """Reset the vector store."""
        try:
            self.client.delete_collection(name=self.collection_name)
            self._collection = None
            logger.info("Vector store reset successfully")
        except Exception as e:
            logger.error(f"Error resetting vector store: {str(e)}")


# Singleton instance
vector_store = VectorStore()
