from typing import List, Dict, Optional
import logging
from bs4 import BeautifulSoup
import requests
from app.config import settings
from app.services.cache_service import CacheService
import hashlib
import json

logger = logging.getLogger(__name__)


class WebSearchService:
    """
    Web search service using Tavily API
    Fetches top-ranking content and extracts headings/metadata
    """

    def __init__(self):
        try:
            from tavily import TavilyClient
            self.tavily_client = TavilyClient(api_key=settings.TAVILY_API_KEY)
            self.cache = CacheService()
            self.max_results = settings.MAX_SEARCH_RESULTS
            logger.info("✅ Tavily search service initialized")
        except ImportError:
            logger.error("❌ tavily-python not installed. Install with: pip install tavily-python")
            raise
        except Exception as e:
            logger.error(f"❌ Failed to initialize Tavily client: {e}")
            raise

    def search_for_cluster(self, query: str, max_results: Optional[int] = None) -> List[Dict]:
        """
        Search web for a keyword/query and return top results with headings

        Args:
            query: Search query (cluster representative keyword)
            max_results: Number of results to return (default: from config)

        Returns:
            List of search results with title, url, headings, content
        """
        if not query or not isinstance(query, str):
            logger.warning("Invalid query provided")
            return []

        max_results = max_results or self.max_results

        # Check cache first
        cache_key = self._generate_search_cache_key(query)
        cached_results = self._get_cached_search(cache_key)
        if cached_results:
            logger.info(f"✅ Cache hit for search query: {query}")
            return cached_results

        try:
            logger.info(f"🔍 Searching Tavily for: '{query}' (max_results={max_results})")

            # Search using Tavily
            response = self.tavily_client.search(
                query=query,
                max_results=max_results,
                include_raw_content=False,  # Don't need full HTML
                include_answer=False,  # Don't need AI-generated answer
                search_depth="basic"  # Use basic search for speed
            )

            results = []

            if 'results' not in response:
                logger.warning(f"No results found for query: {query}")
                return []

            for rank, item in enumerate(response['results'], 1):
                try:
                    result = {
                        'rank': rank,
                        'title': item.get('title', 'Untitled'),
                        'url': item.get('url', ''),
                        'content': item.get('content', '')[:500],  # First 500 chars
                        'headings': self._extract_headings_from_snippet(item.get('content', ''))
                    }
                    results.append(result)
                    logger.debug(f"Processed result {rank}: {result['title']}")

                except Exception as e:
                    logger.warning(f"Failed to process search result {rank}: {e}")
                    continue

            logger.info(f"✅ Found {len(results)} results for query: {query}")

            # Cache the results
            self._cache_search_results(cache_key, results)

            return results

        except Exception as e:
            logger.error(f"❌ Tavily search failed for '{query}': {e}")
            return []

    def _extract_headings_from_snippet(self, content: str) -> Dict[str, List[str]]:
        """
        Extract heading-like structures from content snippet
        Since Tavily doesn't return HTML, we look for patterns
        """
        headings = {
            'h1': [],
            'h2': [],
            'h3': []
        }

        if not content:
            return headings

        # Split into sentences/lines
        lines = content.split('\n')

        for line in lines:
            line = line.strip()

            # Heuristics for headings:
            # - Short lines (< 80 chars)
            # - Title case or ALL CAPS
            # - Ends without punctuation or with colon

            if len(line) < 80 and len(line) > 10:
                # Check if it looks like a heading
                if line.istitle() or line.isupper():
                    headings['h2'].append(line)
                elif line.endswith(':') and not line.endswith('...'):
                    headings['h2'].append(line.rstrip(':'))

        return headings

    def fetch_and_extract_headings(self, url: str) -> Dict[str, List[str]]:
        """
        Fetch a URL and extract actual HTML headings
        Use as fallback or for enhanced extraction

        Args:
            url: URL to fetch

        Returns:
            Dict with h1, h2, h3 headings
        """
        headings = {
            'h1': [],
            'h2': [],
            'h3': []
        }

        try:
            logger.debug(f"Fetching URL for heading extraction: {url}")

            # Fetch with timeout
            response = requests.get(
                url,
                timeout=10,
                headers={'User-Agent': 'Mozilla/5.0 (compatible; ContentBot/1.0)'}
            )

            if response.status_code != 200:
                logger.warning(f"Failed to fetch {url}: HTTP {response.status_code}")
                return headings

            # Parse HTML
            soup = BeautifulSoup(response.content, 'lxml')

            # Extract headings
            for tag in ['h1', 'h2', 'h3']:
                elements = soup.find_all(tag)
                headings[tag] = [elem.get_text(strip=True) for elem in elements if elem.get_text(strip=True)]

            logger.debug(f"Extracted {sum(len(v) for v in headings.values())} headings from {url}")

        except requests.Timeout:
            logger.warning(f"Timeout fetching URL: {url}")
        except Exception as e:
            logger.warning(f"Failed to extract headings from {url}: {e}")

        return headings

    def _generate_search_cache_key(self, query: str) -> str:
        """Generate cache key for search query"""
        query_hash = hashlib.sha256(query.lower().encode('utf-8')).hexdigest()[:16]
        return f"search:{query_hash}"

    def _get_cached_search(self, cache_key: str) -> Optional[List[Dict]]:
        """Get cached search results"""
        try:
            from app.services.cache_service import redis_client, REDIS_AVAILABLE

            if not REDIS_AVAILABLE:
                return None

            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)

            return None

        except Exception as e:
            logger.debug(f"Cache read failed: {e}")
            return None

    def _cache_search_results(self, cache_key: str, results: List[Dict]):
        """Cache search results for 24 hours"""
        try:
            from app.services.cache_service import redis_client, REDIS_AVAILABLE

            if not REDIS_AVAILABLE:
                return

            redis_client.setex(
                cache_key,
                settings.CACHE_TTL_SECONDS,
                json.dumps(results)
            )
            logger.debug(f"Cached search results: {cache_key}")

        except Exception as e:
            logger.warning(f"Failed to cache search results: {e}")
