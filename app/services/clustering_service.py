import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from typing import List, Tuple, Optional
import hdbscan
import logging

logger = logging.getLogger(__name__)

class ClusteringService:
    
    @staticmethod
    def cluster_with_hdbscan(embeddings: np.ndarray, min_cluster_size: int = 2) -> Tuple[np.ndarray, int]:
        """
        Cluster using HDBSCAN (automatically determines number of clusters)
        Returns: (cluster_labels, num_clusters)
        """
        try:
            logger.info(f"🔄 Clustering with HDBSCAN (min_cluster_size={min_cluster_size})...")
            
            clusterer = hdbscan.HDBSCAN(
                min_cluster_size=min_cluster_size,
                min_samples=1,
                metric='euclidean',
                cluster_selection_epsilon=0.0
            )
            
            cluster_labels = clusterer.fit_predict(embeddings)

            # HDBSCAN assigns -1 to noise points, reassign them to their own clusters
            unique_labels = set(cluster_labels)
            num_clusters = len([l for l in unique_labels if l != -1])

            # Optimized: Reassign noise points using vectorized operations
            noise_mask = cluster_labels == -1
            if np.any(noise_mask):
                # Count noise points
                num_noise = np.sum(noise_mask)
                max_label = cluster_labels.max()

                # Assign sequential cluster IDs to noise points
                noise_indices = np.where(noise_mask)[0]
                new_labels = np.arange(max_label + 1, max_label + 1 + num_noise)
                cluster_labels[noise_indices] = new_labels

            num_clusters = len(set(cluster_labels))
            logger.info(f"✅ HDBSCAN found {num_clusters} clusters (including {num_noise if np.any(noise_mask) else 0} noise points)")
            
            return cluster_labels, num_clusters
            
        except Exception as e:
            logger.error(f"❌ HDBSCAN failed: {e}")
            # Fallback to KMeans
            return ClusteringService.cluster_with_kmeans(embeddings)
    
    @staticmethod
    def cluster_with_kmeans(embeddings: np.ndarray, max_k: int = 10) -> Tuple[np.ndarray, int]:
        """
        Cluster using KMeans with automatic K selection using elbow method
        Returns: (cluster_labels, num_clusters)
        """
        n_samples = len(embeddings)
        
        # Determine optimal number of clusters
        if n_samples <= 3:
            optimal_k = n_samples
        else:
            # Try k from 2 to min(max_k, n_samples)
            max_k = min(max_k, n_samples)
            optimal_k = ClusteringService._find_optimal_k(embeddings, max_k)
        
        logger.info(f"🔄 Clustering with KMeans (k={optimal_k})...")
        
        kmeans = KMeans(n_clusters=optimal_k, random_state=42, n_init=10)
        cluster_labels = kmeans.fit_predict(embeddings)
        
        logger.info(f"✅ KMeans created {optimal_k} clusters")
        
        return cluster_labels, optimal_k
    
    @staticmethod
    def _find_optimal_k(embeddings: np.ndarray, max_k: int) -> int:
        """
        Find optimal K using silhouette score
        """
        n_samples = len(embeddings)
        min_k = 2
        max_k = min(max_k, n_samples - 1)
        
        if max_k < min_k:
            return min_k
        
        best_k = min_k
        best_score = -1
        
        for k in range(min_k, max_k + 1):
            try:
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                labels = kmeans.fit_predict(embeddings)
                score = silhouette_score(embeddings, labels)
                
                if score > best_score:
                    best_score = score
                    best_k = k
            except:
                continue
        
        logger.info(f"📊 Optimal K={best_k} (silhouette score: {best_score:.3f})")
        return best_k
    
    @staticmethod
    def get_cluster_representative(keywords: List[str], embeddings: np.ndarray) -> str:
        """
        Find the most representative keyword in a cluster (closest to centroid)
        """
        if len(keywords) == 0:
            return ""
        
        if len(keywords) == 1:
            return keywords[0]
        
        # Calculate centroid
        centroid = np.mean(embeddings, axis=0)
        
        # Find closest keyword to centroid
        distances = np.linalg.norm(embeddings - centroid, axis=1)
        closest_idx = np.argmin(distances)
        
        return keywords[closest_idx]