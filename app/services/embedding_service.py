from sentence_transformers import SentenceTransformer
from typing import List, Optional
import numpy as np
import logging
from app.config import settings
from app.services.cache_service import CacheService

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """
        Initialize embedding service with lazy loading
        all-MiniLM-L6-v2: 384 dimensions, fast and efficient
        """
        self.model_name = model_name
        self.embedding_dim = 384
        self._model: Optional[SentenceTransformer] = None
        self.batch_size = settings.EMBEDDING_BATCH_SIZE
        logger.info(f"🔧 Embedding service initialized (model will be loaded on first use)")

    def _load_model(self):
        """Lazy load the model only when needed"""
        if self._model is None:
            logger.info(f"📦 Loading embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            logger.info(f"✅ Embedding model loaded (dim: {self.embedding_dim})")

    @property
    def model(self) -> SentenceTransformer:
        """Get model, loading it if necessary"""
        self._load_model()
        return self._model
    
    def generate_embeddings(self, texts: List[str], use_cache: bool = True) -> np.ndarray:
        """
        Generate embeddings for a list of texts with caching and batching
        Returns: numpy array of shape (len(texts), embedding_dim)
        """
        if not texts:
            return np.array([])

        logger.info(f"🔄 Generating embeddings for {len(texts)} texts...")

        # Try to get cached embeddings
        if use_cache:
            cached_embeddings, texts_to_compute = CacheService.get_embeddings_batch(texts)

            # If all embeddings are cached, return immediately
            if not texts_to_compute:
                logger.info(f"✅ All {len(texts)} embeddings loaded from cache")
                return np.array([emb for emb in cached_embeddings if emb is not None])

            logger.info(f"🔄 Computing {len(texts_to_compute)} new embeddings")
        else:
            cached_embeddings = [None] * len(texts)
            texts_to_compute = texts

        # Compute missing embeddings in batches
        text_to_embedding_map = {}
        all_computed_embeddings = []

        for i in range(0, len(texts_to_compute), self.batch_size):
            batch = texts_to_compute[i:i+self.batch_size]
            logger.debug(f"Processing embedding batch {i}-{i+len(batch)}")
            batch_embeddings = self.model.encode(batch, show_progress_bar=False, batch_size=self.batch_size)
            all_computed_embeddings.append(batch_embeddings)

            # Map text to embedding for cache storage
            for text, embedding in zip(batch, batch_embeddings):
                text_to_embedding_map[text] = embedding.tolist()

        # Cache newly computed embeddings
        if use_cache and text_to_embedding_map:
            CacheService.set_embeddings_batch(
                list(text_to_embedding_map.keys()),
                list(text_to_embedding_map.values())
            )

        # Reconstruct final embeddings array maintaining original order
        final_embeddings = []
        for i, text in enumerate(texts):
            if cached_embeddings[i] is not None:
                final_embeddings.append(cached_embeddings[i])
            else:
                final_embeddings.append(text_to_embedding_map[text])

        embeddings = np.array(final_embeddings)
        logger.info(f"✅ Generated/retrieved {len(embeddings)} embeddings")

        return embeddings
    
    def generate_single_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        embedding = self.model.encode([text])[0]
        return embedding.tolist()

# Singleton instance
_embedding_service = None

def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service