"""
Generator Module

Gemini-based response generation for the RAG system.
"""

from typing import Dict, Any, List

import google.generativeai as genai

from app.core.config import config
from app.core.logging import get_logger


logger = get_logger(__name__)


class Generator:
    """Gemini-based response generator."""
    
    def __init__(self):
        """Initialize Gemini generator."""
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model_name = config.GEMINI_GENERATION_MODEL
        self.model = genai.GenerativeModel(self.model_name)
        logger.info(f"Generator initialized with model: {self.model_name}")
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ) -> str:
        """
        Generate response from prompt.
        
        Args:
            prompt: Input prompt
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate
        
        Returns:
            Generated text response
        """
        try:
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
            
            response = self.model.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            result = response.text.strip()
            logger.info(f"Generated response of length {len(result)}")
            return result
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            raise

    def generate_stream(
        self,
        prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ):
        """
        Generate streaming response from prompt.
        
        Args:
            prompt: Input prompt
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate
        
        Yields:
            Chunks of text response
        """
        try:
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
            
            response = self.model.generate_content(
                prompt,
                generation_config=generation_config,
                stream=True
            )
            
            for chunk in response:
                if chunk.text:
                    yield chunk.text
            
        except Exception as e:
            logger.error(f"Error generating streaming response: {str(e)}")
            raise
    
    def generate_with_sources(
        self,
        prompt: str,
        context_chunks: List[str]
    ) -> Dict[str, Any]:
        """
        Generate response and verify it's grounded.
        
        Args:
            prompt: Input prompt with context
            context_chunks: Source chunks for verification
        
        Returns:
            Generated response and verification status
        """
        try:
            # Generate initial response
            response = self.generate(prompt)
            
            # Check if response contains hallucination indicators
            is_grounded = self._verify_grounding(response, context_chunks)
            
            return {
                "response": response,
                "is_grounded": is_grounded
            }
            
        except Exception as e:
            logger.error(f"Error generating with sources: {str(e)}")
            raise
    
    def _verify_grounding(self, response: str, context_chunks: List[str]) -> bool:
        """
        Verify that response is grounded in context.
        
        Args:
            response: Generated response
            context_chunks: Source chunks
        
        Returns:
            True if response appears grounded
        """
        # Simple heuristic check
        # Check for common hallucination phrases
        hallucination_phrases = [
            "as an AI",
            "my knowledge cutoff",
            "i cannot verify",
            "outside the provided"
        ]
        
        response_lower = response.lower()
        
        for phrase in hallucination_phrases:
            if phrase in response_lower:
                return False
        
        # Check if response is too short
        if len(response.split()) < 5:
            return False
            
        return True


# Singleton instance
generator = Generator()
