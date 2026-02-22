"""
Retriever Module

Cosine similarity-based retrieval for relevant document chunks.
"""

from typing import List, Dict, Any

from app.core.config import config
from app.core.logging import get_logger
from app.db.vector_store import vector_store
from app.rag.embedding_service import embedding_service


logger = get_logger(__name__)


class Retriever:
    """Document chunk retriever using cosine similarity."""
    
    def __init__(self):
        """Initialize retriever."""
        self.top_k = config.TOP_K_RESULTS
        self.threshold = config.SIMILARITY_THRESHOLD
        logger.info(f"Retriever initialized with top_k={self.top_k}, threshold={self.threshold}")
    
    def retrieve(
        self,
        query: str,
        top_k: int = None,
        threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: User query
            top_k: Number of results to retrieve
            threshold: Similarity threshold
        
        Returns:
            List of relevant chunks with metadata
        """
        try:
            # Generate query embedding
            query_embedding = embedding_service.embed_query(query)
            
            # Search vector store
            results = vector_store.search(
                query_embedding=query_embedding,
                top_k=top_k or self.top_k,
                threshold=threshold or self.threshold
            )
            
            logger.info(f"Retrieved {len(results)} relevant chunks for query")
            return results
            
        except Exception as e:
            logger.error(f"Error during retrieval: {str(e)}")
            return []
    
    def get_context_chunks(self, query: str, top_k: int = None) -> List[str]:
        """
        Get context chunks as text for prompt building.
        
        Args:
            query: User query
            top_k: Number of chunks
        
        Returns:
            List of chunk texts
        """
        results = self.retrieve(query, top_k=top_k)
        return [result["chunk_text"] for result in results]
    
    def get_sources_with_metadata(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        Get sources with full metadata.
        
        Args:
            query: User query
            top_k: Number of sources
        
        Returns:
            List of sources with metadata
        """
        return self.retrieve(query, top_k=top_k)


# Singleton instance
retriever = Retriever()
