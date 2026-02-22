"""
Query Service Module

Handles query processing pipeline: embed, retrieve, generate, format response.
"""

from typing import Dict, Any, List

from app.core.config import config
from app.core.logging import get_logger
from app.rag.retriever import retriever
from app.rag.prompt_builder import prompt_builder
from app.rag.generator import generator


logger = get_logger(__name__)


class QueryService:
    """Service for processing queries."""
    
    def __init__(self):
        """Initialize query service."""
        logger.info("Query service initialized")
    
    def process_query(
        self,
        question: str,
        top_k: int = None
    ) -> Dict[str, Any]:
        """
        Process a user query through the RAG pipeline.
        
        Args:
            question: User question
            top_k: Number of chunks to retrieve
        
        Returns:
            Query result with answer, sources, and confidence
        """
        try:
            # Retrieve relevant chunks
            retrieved_chunks = retriever.retrieve(question, top_k=top_k)
            
            if not retrieved_chunks:
                return {
                    "answer": "I don't know based on the provided documents.",
                    "sources": [],
                    "confidence": 0.0
                }
            
            logger.info(f"Retrieved {len(retrieved_chunks)} relevant chunks")
            
            # Extract context chunks and metadata
            context_chunks = [chunk["chunk_text"] for chunk in retrieved_chunks]
            metadata_list = [chunk.get("metadata", {}) for chunk in retrieved_chunks]
            
            # Build prompt
            prompt = prompt_builder.build_query_prompt(
                question,
                context_chunks,
                metadata_list
            )
            
            logger.info("Generated grounded prompt")
            
            # Generate response
            response = generator.generate(prompt)
            
            # Check if response is grounded
            is_grounded = self._check_grounding(response, context_chunks)
            
            if not is_grounded:
                response = "I don't know based on the provided documents."
            
            # Calculate confidence based on similarity scores
            confidence = self._calculate_confidence(retrieved_chunks)
            
            # Format sources
            sources = self._format_sources(retrieved_chunks)
            
            logger.info(f"Query processed successfully with confidence {confidence}")
            
            return {
                "answer": response,
                "sources": sources,
                "confidence": confidence
            }
            
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            raise

    def process_query_stream(
        self,
        question: str,
        top_k: int = None
    ):
        """
        Process a user query and stream the response.
        
        Args:
            question: User question
            top_k: Number of chunks to retrieve
        
        Yields:
            JSON strings for SSE
        """
        import json
        try:
            # Retrieve relevant chunks
            retrieved_chunks = retriever.retrieve(question, top_k=top_k)
            
            if not retrieved_chunks:
                yield json.dumps({
                    "answer": "I don't know based on the provided documents.",
                    "sources": [],
                    "confidence": 0.0,
                    "done": True
                })
                return
            
            # Extract context chunks and metadata
            context_chunks = [chunk["chunk_text"] for chunk in retrieved_chunks]
            metadata_list = [chunk.get("metadata", {}) for chunk in retrieved_chunks]
            
            # Build prompt
            prompt = prompt_builder.build_query_prompt(
                question,
                context_chunks,
                metadata_list
            )
            
            # Format sources and confidence early
            sources = self._format_sources(retrieved_chunks)
            confidence = self._calculate_confidence(retrieved_chunks)
            
            # Send initial sources
            yield json.dumps({
                "sources": sources,
                "confidence": confidence,
                "status": "retrieved"
            })
            
            # Stream response
            full_response = ""
            for chunk in generator.generate_stream(prompt):
                full_response += chunk
                yield json.dumps({
                    "answer_chunk": chunk,
                    "status": "generating"
                })
            
            # Final completion signal
            yield json.dumps({
                "done": True,
                "full_answer": full_response
            })
            
        except Exception as e:
            logger.error(f"Error in streaming query: {str(e)}")
            yield json.dumps({"error": str(e)})
    
    def _check_grounding(self, response: str, context_chunks: List[str]) -> bool:
        """
        Check if response is grounded in context.
        
        Args:
            response: Generated response
            context_chunks: Source chunks
        
        Returns:
            True if grounded
        """
        # Check for rejection phrases
        rejection_phrases = [
            "i don't know",
            "i cannot find",
            "not mentioned",
            "not provided",
            "no information"
        ]
        
        response_lower = response.lower()
        
        # If response is a rejection, it's NOT grounded - reject it
        for phrase in rejection_phrases:
            if phrase in response_lower:
                return False
        
        # Check for hallucination indicators
        hallucination_indicators = [
            "as an AI language model",
            "my knowledge cutoff",
            "i was trained",
            "beyond my knowledge"
        ]
        
        for indicator in hallucination_indicators:
            if indicator in response_lower:
                return False
        
        return True
    
    def _calculate_confidence(self, chunks: List[Dict[str, Any]]) -> float:
        """
        Calculate confidence score from retrieved chunks.
        
        Args:
            chunks: Retrieved chunks with similarity scores
        
        Returns:
            Confidence score between 0 and 1
        """
        if not chunks:
            return 0.0
        
        # Use average of top similarities
        similarities = [chunk.get("similarity", 0.0) for chunk in chunks]
        avg_similarity = sum(similarities) / len(similarities)
        
        # Scale to confidence (boost lower values slightly)
        confidence = min(1.0, avg_similarity * 1.2)
        
        return round(confidence, 2)
    
    def _format_sources(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Format sources for response.
        
        Args:
            chunks: Retrieved chunks
        
        Returns:
            Formatted sources
        """
        sources = []
        
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            source = {
                "document_name": metadata.get("document_name", "Unknown"),
                "chunk_text": chunk.get("chunk_text", "")[:500],  # Limit text length
                "similarity": round(chunk.get("similarity", 0.0), 3)
            }
            sources.append(source)
        
        return sources


# Singleton instance
query_service = QueryService()
