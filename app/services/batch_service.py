from typing import List, Optional
from app.database import db
import logging
import json
import time
from functools import wraps

logger = logging.getLogger(__name__)


def retry_with_exponential_backoff(max_retries: int = 3, base_delay: float = 1.0):
    """
    Decorator for retrying database operations with exponential backoff
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        # Last attempt, re-raise the exception
                        raise

                    # Calculate delay with exponential backoff
                    delay = base_delay * (2 ** attempt)
                    logger.warning(f"⚠️ Attempt {attempt + 1}/{max_retries} failed for {func.__name__}: {e}. Retrying in {delay}s...")
                    time.sleep(delay)

        return wrapper
    return decorator

class BatchService:
    
    @staticmethod
    @retry_with_exponential_backoff(max_retries=3)
    def create_batch(user_id: str, channel_id: str, total_keywords: int = 0) -> dict:
        """Create a new batch in the database"""
        try:
            result = db.table('batches').insert({
                'user_id': user_id,
                'channel_id': channel_id,
                'status': 'processing',
                'total_keywords': total_keywords
            }).execute()
            
            batch = result.data[0]
            logger.info(f"✅ Created batch {batch['id']} for user {user_id}")
            return batch
            
        except Exception as e:
            logger.error(f"❌ Failed to create batch: {e}")
            raise
    
    @staticmethod
    def update_batch_status(batch_id: str, status: str, total_keywords: Optional[int] = None):
        """Update batch status"""
        try:
            update_data = {'status': status}
            if total_keywords is not None:
                update_data['total_keywords'] = total_keywords
            
            db.table('batches').update(update_data).eq('id', batch_id).execute()
            logger.info(f"✅ Updated batch {batch_id} to status: {status}")
            
        except Exception as e:
            logger.error(f"❌ Failed to update batch: {e}")
            raise
    
    @staticmethod
    @retry_with_exponential_backoff(max_retries=3)
    def insert_keywords(batch_id: str, keywords: List[dict]) -> List[dict]:
        """Insert processed keywords into database"""
        try:
            keyword_records = [
                {
                    'batch_id': batch_id,
                    'raw_keyword': kw['raw_keyword'],
                    'cleaned_keyword': kw['cleaned_keyword'],
                    'normalized_keyword': kw['normalized_keyword']
                }
                for kw in keywords
            ]
            
            result = db.table('keywords').insert(keyword_records).execute()
            logger.info(f"✅ Inserted {len(keyword_records)} keywords for batch {batch_id}")
            return result.data
            
        except Exception as e:
            logger.error(f"❌ Failed to insert keywords: {e}")
            raise
    
    @staticmethod
    def update_keyword_embeddings(keyword_id: str, embedding: List[float]):
        """Update keyword with embedding vector"""
        try:
            # Convert embedding to string format for pgvector: '[0.1, 0.2, ...]'
            embedding_str = json.dumps(embedding)

            db.table('keywords').update({
                'embedding': embedding_str
            }).eq('id', keyword_id).execute()

        except Exception as e:
            logger.error(f"❌ Failed to update embedding for keyword {keyword_id}: {e}")
            raise

    @staticmethod
    def batch_update_keyword_embeddings(keyword_embeddings: List[dict]):
        """
        Batch update keywords with embeddings (optimized for bulk operations)
        keyword_embeddings: List of {'id': keyword_id, 'embedding': embedding_list}
        """
        try:
            # Supabase doesn't support batch updates directly, so we use upsert
            # Alternatively, use a database function or update one by one with connection pooling
            update_count = 0
            batch_size = 50  # Process in smaller batches to avoid timeout

            for i in range(0, len(keyword_embeddings), batch_size):
                batch = keyword_embeddings[i:i+batch_size]

                for item in batch:
                    embedding_str = json.dumps(item['embedding'])
                    db.table('keywords').update({
                        'embedding': embedding_str
                    }).eq('id', item['id']).execute()
                    update_count += 1

            logger.info(f"✅ Batch updated {update_count} keyword embeddings")

        except Exception as e:
            logger.error(f"❌ Failed to batch update embeddings: {e}")
            raise
    
    @staticmethod
    def update_keyword_cluster(keyword_id: str, cluster_id: int):
        """Update keyword with cluster assignment"""
        try:
            db.table('keywords').update({
                'cluster_id': cluster_id
            }).eq('id', keyword_id).execute()

        except Exception as e:
            logger.error(f"❌ Failed to update cluster for keyword {keyword_id}: {e}")
            raise

    @staticmethod
    @retry_with_exponential_backoff(max_retries=3)
    def batch_update_keyword_clusters(keyword_clusters: List[dict]):
        """
        Batch update keywords with cluster assignments
        keyword_clusters: List of {'id': keyword_id, 'cluster_id': cluster_id}
        """
        try:
            update_count = 0
            batch_size = 50

            for i in range(0, len(keyword_clusters), batch_size):
                batch = keyword_clusters[i:i+batch_size]

                for item in batch:
                    db.table('keywords').update({
                        'cluster_id': item['cluster_id']
                    }).eq('id', item['id']).execute()
                    update_count += 1

            logger.info(f"✅ Batch updated {update_count} keyword cluster assignments")

        except Exception as e:
            logger.error(f"❌ Failed to batch update clusters: {e}")
            raise
    
    @staticmethod
    def create_cluster(batch_id: str, cluster_number: int, keywords_count: int, representative_keyword: str) -> dict:
        """Create a cluster record"""
        try:
            result = db.table('clusters').insert({
                'batch_id': batch_id,
                'cluster_number': cluster_number,
                'keywords_count': keywords_count,
                'representative_keyword': representative_keyword
            }).execute()
            
            return result.data[0]
            
        except Exception as e:
            logger.error(f"❌ Failed to create cluster: {e}")
            raise
    
    @staticmethod
    def get_batch(batch_id: str) -> Optional[dict]:
        """Get batch by ID"""
        try:
            result = db.table('batches').select('*').eq('id', batch_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"❌ Failed to get batch: {e}")
            return None
    
    @staticmethod
    def get_keywords_by_batch(batch_id: str) -> List[dict]:
        """Get all keywords for a batch"""
        try:
            result = db.table('keywords').select('*').eq('batch_id', batch_id).execute()
            return result.data
        except Exception as e:
            logger.error(f"❌ Failed to get keywords: {e}")
            return []
    
    @staticmethod
    def get_clusters_by_batch(batch_id: str) -> List[dict]:
        """Get all clusters for a batch"""
        try:
            result = db.table('clusters').select('*').eq('batch_id', batch_id).order('cluster_number').execute()
            return result.data
        except Exception as e:
            logger.error(f"❌ Failed to get clusters: {e}")
            return []

    # ======== NEW METHODS FOR SEARCH RESULTS, OUTLINES, POST IDEAS ========

    @staticmethod
    @retry_with_exponential_backoff(max_retries=3)
    def save_search_results(cluster_id: str, results: List[dict]) -> List[dict]:
        """Save search results for a cluster"""
        try:
            records = []
            for result in results:
                record = {
                    'cluster_id': cluster_id,
                    'rank': result.get('rank', 0),
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'headings': json.dumps(result.get('headings', {})),
                    'content_summary': result.get('content', '')[:500]
                }
                records.append(record)

            if records:
                result = db.table('search_results').insert(records).execute()
                logger.info(f"✅ Saved {len(records)} search results for cluster {cluster_id}")
                return result.data
            return []

        except Exception as e:
            logger.error(f"❌ Failed to save search results: {e}")
            raise

    @staticmethod
    @retry_with_exponential_backoff(max_retries=3)
    def save_outline(cluster_id: str, outline: dict) -> dict:
        """Save generated outline for a cluster"""
        try:
            result = db.table('outlines').insert({
                'cluster_id': cluster_id,
                'structure': json.dumps(outline)
            }).execute()

            logger.info(f"✅ Saved outline for cluster {cluster_id}")
            return result.data[0] if result.data else {}

        except Exception as e:
            logger.error(f"❌ Failed to save outline: {e}")
            raise

    @staticmethod
    @retry_with_exponential_backoff(max_retries=3)
    def save_post_idea(cluster_id: str, post_idea: dict) -> dict:
        """Save generated post idea for a cluster"""
        try:
            result = db.table('post_ideas').insert({
                'cluster_id': cluster_id,
                'title': post_idea.get('title', ''),
                'description': post_idea.get('description', ''),
                'target_audience': post_idea.get('target_audience', ''),
                'key_points': json.dumps(post_idea.get('key_points', [])),
                'estimated_word_count': post_idea.get('estimated_word_count', 1500)
            }).execute()

            logger.info(f"✅ Saved post idea for cluster {cluster_id}")
            return result.data[0] if result.data else {}

        except Exception as e:
            logger.error(f"❌ Failed to save post idea: {e}")
            raise

    @staticmethod
    def get_cluster_with_details(cluster_id: str) -> dict:
        """Get cluster with all related data (search results, outline, post idea)"""
        try:
            cluster = db.table('clusters').select('*').eq('id', cluster_id).execute()
            search_results = db.table('search_results').select('*').eq('cluster_id', cluster_id).order('rank').execute()
            outline = db.table('outlines').select('*').eq('cluster_id', cluster_id).execute()
            post_idea = db.table('post_ideas').select('*').eq('cluster_id', cluster_id).execute()

            return {
                'cluster': cluster.data[0] if cluster.data else None,
                'search_results': search_results.data,
                'outline': json.loads(outline.data[0]['structure']) if outline.data else None,
                'post_idea': {
                    'title': post_idea.data[0]['title'],
                    'description': post_idea.data[0]['description'],
                    'target_audience': post_idea.data[0]['target_audience'],
                    'key_points': json.loads(post_idea.data[0]['key_points']),
                    'estimated_word_count': post_idea.data[0]['estimated_word_count']
                } if post_idea.data else None
            }

        except Exception as e:
            logger.error(f"❌ Failed to get cluster details: {e}")
            return {}

    @staticmethod
    def update_cluster_flags(cluster_id: str, search_completed: bool = False,
                            outline_generated: bool = False, post_idea_generated: bool = False):
        """Update cluster completion flags"""
        try:
            update_data = {}
            if search_completed:
                update_data['search_completed'] = True
            if outline_generated:
                update_data['outline_generated'] = True
            if post_idea_generated:
                update_data['post_idea_generated'] = True

            if update_data:
                db.table('clusters').update(update_data).eq('id', cluster_id).execute()
                logger.debug(f"Updated cluster {cluster_id} flags")

        except Exception as e:
            logger.error(f"❌ Failed to update cluster flags: {e}")