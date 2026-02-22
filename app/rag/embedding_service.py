"""
Embedding Service Module

Gemini-based embeddings for text vectorization using google-genai SDK.
"""

from typing import List
from google import genai

from app.core.config import config
from app.core.logging import get_logger


logger = get_logger(__name__)


class EmbeddingService:
    """Gemini-based embedding service using the new google-genai SDK."""
    
    def __init__(self):
        """Initialize Gemini client and configure."""
        self.client = genai.Client(api_key=config.GEMINI_API_KEY)
        self.model_name = config.GEMINI_EMBEDDING_MODEL
        logger.info(f"Embedding service initialized with model: {self.model_name}")
        self._validate_models()
    
    def _validate_models(self):
        """Validate that required models are available."""
        try:
            models = list(self.client.models.list())
            model_names = [m.name for m in models]
            
            # Check if our embedding model is in the list
            matching = [m for m in model_names if self.model_name in m or m in self.model_name]
            if matching:
                logger.info(f"Found embedding model: {matching[0]}")
            else:
                logger.warning(f"Model '{self.model_name}' not found in available models")
        except Exception as e:
            logger.error(f"Could not validate models: {str(e)}", exc_info=True)
    
    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text
        
        Returns:
            Embedding vector
        """
        try:
            response = self.client.models.embed_content(
                model=self.model_name,
                contents=text
            )
            
            embedding = response.embeddings[0].values
            logger.debug(f"Generated embedding for text of length {len(text)}")
            return embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            raise
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of input texts
        
        Returns:
            List of embedding vectors
        """
        try:
            embeddings = []
            for i, text in enumerate(texts):
                emb = self.embed_text(text)
                embeddings.append(emb)
                if (i + 1) % 10 == 0:
                    logger.debug(f"Processed {i + 1}/{len(texts)} texts")
            
            logger.info(f"Generated embeddings for {len(texts)} texts")
            return embeddings
        
        except Exception as e:
            logger.error(f"Error generating embeddings: {str(e)}")
            raise

    def embed_query(self, query: str) -> List[float]:
        """
        Generate embedding for a query.
        
        Args:
            query: User query string
        
        Returns:
            Query embedding vector
        """
        try:
            response = self.client.models.embed_content(
                model=self.model_name,
                contents=query
            )
            
            query_embedding = response.embeddings[0].values
            logger.debug("Generated query embedding")
            return query_embedding
        
        except Exception as e:
            logger.error("Error generating query embedding: " + str(e))
            raise


# Singleton instance
embedding_service = EmbeddingService()
