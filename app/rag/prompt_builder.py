"""
Prompt Builder Module

Constructs grounded prompts for the RAG system.
"""

from typing import List, Dict, Any

from app.core.logging import get_logger


logger = get_logger(__name__)


class PromptBuilder:
    """Builds grounded prompts for Gemini generation."""
    
    def __init__(self):
        """Initialize prompt builder."""
        self.system_prompt = self._get_system_prompt()
        logger.info("Prompt builder initialized")
    
    def _get_system_prompt(self) -> str:
        """
        Get the system prompt that instructs the model on grounding.
        
        Returns:
            System prompt string
        """
        return """You are a helpful AI assistant that answers questions based ONLY on the provided context.

IMPORTANT INSTRUCTIONS:
1. You MUST only answer based on information from the provided documents/context.
2. If you cannot find relevant information in the context to answer a question, you MUST respond with: "I don't know based on the provided documents."
3. Never make up or hallucinate information that is not in the context.
4. Always cite your sources when providing specific information.
5. Be precise and accurate in your responses.

Your task is to provide accurate, grounded answers using only the context given below."""
    
    def build_query_prompt(
        self,
        query: str,
        context_chunks: List[str],
        metadata_list: List[Dict[str, Any]] = None
    ) -> str:
        """
        Build a full prompt with query and context.
        
        Args:
            query: User question
            context_chunks: Retrieved document chunks
            metadata_list: Optional metadata for chunks
        
        Returns:
            Formatted prompt string
        """
        try:
            # Format each chunk with its source
            formatted_context = self._format_context(context_chunks, metadata_list)
            
            # Build full prompt
            full_prompt = f"{self.system_prompt}\n\nCONTEXT:\n{formatted_context}\n\nQUESTION: {query}\n\nANSWER:"
            
            logger.debug(f"Built prompt with {len(context_chunks)} chunks")
            return full_prompt
        
        except Exception as e:
            logger.error(f"Error building prompt: {str(e)}")
            raise

    def _format_context(
        self,
        chunks: List[str],
        metadatas: List[Dict[str, Any]] = None
    ) -> str:
        """
        Format context chunks into readable text.
        
        Args:
            chunks: Text chunks
            metadatas: Metadata for each chunk
        
        Returns:
            Formatted context string
        """
        formatted_parts = []
        
        for i, chunk in enumerate(chunks):
            source_info = ""
            if metadatas and i < len(metadatas):
                meta = metadatas[i]
                doc_name = meta.get("document_name", "Unknown")
                source_info = f"[Source: {doc_name}] "
            
            formatted_parts.append(f"{i + 1}. {source_info}{chunk}")
        
        return "\n\n".join(formatted_parts)

    def build_grounded_response_check(self) -> str:
        """
        Get prompt for checking if response is grounded.
        
        Returns:
            Checking prompt string
        """
        return "After generating your answer, verify that it is solely based on the provided context. If the answer includes information not in context, you should modify it to only include grounded information."


# Singleton instance
prompt_builder = PromptBuilder()
