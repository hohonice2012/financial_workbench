from typing import List
import openai
from app.core.config import settings


class EmbeddingService:
    """Service for generating embeddings using OpenAI-compatible API."""
    
    def __init__(self):
        """Initialize embedding service."""
        self.client = openai.OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self.max_tokens = 8000  # Safe limit for embedding model
        self.enabled = settings.ENABLE_EMBEDDINGS
    
    def truncate_text(self, text: str, max_tokens: int = None) -> str:
        """
        Truncate text to fit within token limit.
        
        Args:
            text: Input text
            max_tokens: Maximum tokens (default: self.max_tokens)
            
        Returns:
            Truncated text
        """
        if max_tokens is None:
            max_tokens = self.max_tokens
        
        # Rough estimation: 1 token ≈ 4 characters
        max_chars = max_tokens * 4
        
        if len(text) <= max_chars:
            return text
        
        return text[:max_chars]
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text.
        
        Args:
            text: Input text
            
        Returns:
            Embedding vector (empty list if embeddings are disabled)
        """
        # Return empty list if embeddings are disabled
        if not self.enabled:
            return []
        
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        # Truncate text if needed
        text = self.truncate_text(text)
        
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            
            embedding = response.data[0].embedding
            return embedding
        except Exception as e:
            # Return empty list instead of raising error
            print(f"Warning: Failed to generate embedding: {str(e)}")
            return []
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of input texts
            
        Returns:
            List of embedding vectors (empty lists if embeddings are disabled)
        """
        if not texts:
            return []
        
        # Return empty lists if embeddings are disabled
        if not self.enabled:
            return [[] for _ in texts]
        
        # Truncate all texts
        truncated_texts = [self.truncate_text(text) for text in texts]
        
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=truncated_texts
            )
            
            embeddings = [item.embedding for item in response.data]
            return embeddings
        except Exception as e:
            # Return empty lists instead of raising error
            print(f"Warning: Failed to generate embeddings: {str(e)}")
            return [[] for _ in texts]
    
    def prepare_report_text_for_embedding(
        self,
        full_text: str,
        title: str = '',
        summary: str = ''
    ) -> str:
        """
        Prepare report text for embedding generation.
        
        Combines title, summary, and beginning of full text.
        
        Args:
            full_text: Full report text
            title: Report title
            summary: Report summary (if available)
            
        Returns:
            Prepared text for embedding
        """
        parts = []
        
        if title:
            parts.append(f"Title: {title}")
        
        if summary:
            parts.append(f"Summary: {summary}")
        
        # Add first part of full text
        if full_text:
            # Take first 6000 tokens worth of content (~ 24000 chars)
            text_portion = full_text[:24000]
            parts.append(f"Content: {text_portion}")
        
        combined_text = '\n\n'.join(parts)
        
        return combined_text


# Create singleton instance
embedding_service = EmbeddingService()
