from typing import Optional, List
import hashlib
import json
import logging
from app.config import settings

logger = logging.getLogger(__name__)

# Lazy import for Upstash Redis (optional dependency)
try:
    if settings.UPSTASH_REDIS_REST_URL and settings.UPSTASH_REDIS_REST_TOKEN:
        from upstash_redis import Redis
        redis_client = Redis(
            url=settings.UPSTASH_REDIS_REST_URL,
            token=settings.UPSTASH_REDIS_REST_TOKEN
        )
        REDIS_AVAILABLE = True
        logger.info("✅ Upstash Redis client initialized successfully")
    else:
        REDIS_AVAILABLE = False
        logger.info("⚠️ Upstash Redis not configured, caching disabled")
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("⚠️ upstash-redis package not installed, caching disabled")
except Exception as e:
    REDIS_AVAILABLE = False
    logger.warning(f"⚠️ Failed to initialize Upstash Redis: {e}, caching disabled")


class CacheService:
    """
    Redis-based caching service for embeddings and other expensive operations
    Falls back to no-op if Redis is unavailable
    """

    @staticmethod
    def _generate_cache_key(text: str, prefix: str = "emb") -> str:
        """Generate a cache key from text using hash"""
        text_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
        return f"{prefix}:{text_hash}"

    @staticmethod
    def get_embedding(text: str) -> Optional[List[float]]:
        """
        Get cached embedding for a text
        Returns None if not found or Redis unavailable
        """
        if not REDIS_AVAILABLE:
            return None

        try:
            cache_key = CacheService._generate_cache_key(text)
            cached_data = redis_client.get(cache_key)

            if cached_data:
                logger.debug(f"✅ Cache hit for text: {text[:50]}...")
                return json.loads(cached_data)

            logger.debug(f"❌ Cache miss for text: {text[:50]}...")
            return None

        except Exception as e:
            logger.warning(f"⚠️ Cache get failed: {e}")
            return None

    @staticmethod
    def set_embedding(text: str, embedding: List[float], ttl: Optional[int] = None):
        """
        Cache an embedding for a text
        ttl: Time to live in seconds (default: from config)
        """
        if not REDIS_AVAILABLE:
            return

        try:
            cache_key = CacheService._generate_cache_key(text)
            embedding_json = json.dumps(embedding)
            ttl = ttl or settings.CACHE_TTL_SECONDS

            redis_client.setex(cache_key, ttl, embedding_json)
            logger.debug(f"✅ Cached embedding for text: {text[:50]}... (TTL: {ttl}s)")

        except Exception as e:
            logger.warning(f"⚠️ Cache set failed: {e}")

    @staticmethod
    def get_embeddings_batch(texts: List[str]) -> tuple[List[Optional[List[float]]], List[str]]:
        """
        Get cached embeddings for multiple texts
        Returns: (cached_embeddings, texts_to_compute)
        - cached_embeddings: List with embeddings or None for cache misses
        - texts_to_compute: List of texts that need to be computed
        """
        if not REDIS_AVAILABLE:
            return [None] * len(texts), texts

        cached_embeddings = []
        texts_to_compute = []

        for text in texts:
            cached = CacheService.get_embedding(text)
            cached_embeddings.append(cached)

            if cached is None:
                texts_to_compute.append(text)

        hit_rate = (len(texts) - len(texts_to_compute)) / len(texts) * 100 if texts else 0
        logger.info(f"📊 Cache hit rate: {hit_rate:.1f}% ({len(texts) - len(texts_to_compute)}/{len(texts)})")

        return cached_embeddings, texts_to_compute

    @staticmethod
    def set_embeddings_batch(texts: List[str], embeddings: List[List[float]], ttl: Optional[int] = None):
        """
        Cache multiple embeddings at once
        """
        if not REDIS_AVAILABLE:
            return

        if len(texts) != len(embeddings):
            logger.error("⚠️ Texts and embeddings length mismatch")
            return

        for text, embedding in zip(texts, embeddings):
            CacheService.set_embedding(text, embedding, ttl)

        logger.info(f"✅ Cached {len(embeddings)} embeddings")

    @staticmethod
    def clear_cache(pattern: str = "emb:*"):
        """
        Clear cache by pattern (use with caution)
        """
        if not REDIS_AVAILABLE:
            return

        try:
            keys = redis_client.keys(pattern)
            if keys:
                redis_client.delete(*keys)
                logger.info(f"✅ Cleared {len(keys)} cache entries matching '{pattern}'")
            else:
                logger.info(f"ℹ️ No cache entries found matching '{pattern}'")

        except Exception as e:
            logger.error(f"❌ Failed to clear cache: {e}")
