"""
Chunking Module

Text chunking with semantic preservation for document processing.
"""

import re
from typing import List, Dict, Any

from app.core.config import config
from app.core.logging import get_logger


logger = get_logger(__name__)


class TextChunker:
    """Text chunker with recursive semantic boundary detection."""
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None
    ):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Maximum chunk size in characters
            chunk_overlap: Overlap between chunks in characters
        """
        self.chunk_size = chunk_size or config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP
        # Separators ordered from most semantic to least semantic
        self.separators = ["\n\n", "\n", ". ", " ", ""]
    
    def chunk_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Chunk text into smaller pieces using recursive strategy.
        
        Args:
            text: Input text to chunk
            metadata: Optional metadata to attach to chunks
        
        Returns:
            List of chunk dictionaries with text and metadata
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for chunking")
            return []
        
        # Clean text
        text = self._clean_text(text)
        
        # Split text recursively
        raw_chunks = self._recursive_split(text, self.separators)
        
        # Merge small chunks to reach target chunk size
        merged_chunks = self._merge_chunks(raw_chunks)
        
        # Create final chunk objects with metadata
        final_chunks = []
        for i, chunk_text in enumerate(merged_chunks):
            chunk_metadata = {
                "chunk_index": i,
                "char_count": len(chunk_text),
                "word_count": len(chunk_text.split())
            }
            if metadata:
                chunk_metadata.update(metadata)
                
            final_chunks.append({
                "text": chunk_text,
                "metadata": chunk_metadata
            })
            
        logger.info(f"Created {len(final_chunks)} chunks from text")
        return final_chunks
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Replace non-breaking spaces
        text = text.replace('\xa0', ' ')
        # Replace multiple spaces within a line but keep newlines
        text = re.sub(r'[ \t]+', ' ', text)
        return text.strip()
    
    def _recursive_split(self, text: str, separators: List[str]) -> List[str]:
        """Split text recursively using a list of separators."""
        if len(text) <= self.chunk_size:
            return [text]
            
        # Find the best separator to split on
        separator = separators[-1]  # Default to last separator (empty string)
        new_separators = []
        
        for i, s in enumerate(separators):
            if s == "":
                separator = s
                break
            if s in text:
                separator = s
                new_separators = separators[i+1:]
                break
                
        # Split the text
        if separator != "":
            splits = text.split(separator)
        else:
            splits = list(text)
            
        # Reconstruct chunks which are within limit and recursively split those that aren't
        final_chunks = []
        good_splits = []
        
        for s in splits:
            if len(s) <= self.chunk_size:
                good_splits.append(s)
            else:
                if good_splits:
                    final_chunks.append(separator.join(good_splits))
                    good_splits = []
                final_chunks.extend(self._recursive_split(s, new_separators))
                
        if good_splits:
            final_chunks.append(separator.join(good_splits))
            
        return final_chunks

    def _merge_chunks(self, chunks: List[str]) -> List[str]:
        """Merge small chunks together while respecting overlap."""
        if not chunks:
            return []
            
        merged = []
        current_chunk = []
        current_length = 0
        
        for chunk in chunks:
            if current_length + len(chunk) > self.chunk_size and current_chunk:
                merged.append(" ".join(current_chunk))
                
                # Handing overlap - keep last few items from current_chunk 
                # until they reach chunk_overlap
                overlap_items = []
                overlap_len = 0
                for item in reversed(current_chunk):
                    if overlap_len + len(item) > self.chunk_overlap and overlap_items:
                        break
                    overlap_items.insert(0, item)
                    overlap_len += len(item) + 1
                    
                current_chunk = overlap_items
                current_length = overlap_len
                
            current_chunk.append(chunk)
            current_length += len(chunk) + 1
            
        if current_chunk:
            merged.append(" ".join(current_chunk))
            
        return merged


# Singleton instance
text_chunker = TextChunker()
