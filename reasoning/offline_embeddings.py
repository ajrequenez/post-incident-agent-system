"""Offline embedding generation and similarity search using sentence-transformers.

This module enables semantic similarity search without external API calls,
using locally-run transformer models for embedding generation.
"""

import os
import json
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingConfig:
    """Configuration for embedding model."""
    model_name: str
    dimension: int
    max_sequence_length: int
    normalize: bool = True


@dataclass
class SimilarityResult:
    """Result from similarity search."""
    incident_id: str
    score: float
    data: Dict[str, Any]
    embedding: Optional[List[float]] = None


class OfflineEmbeddings:
    """Offline embedding generation and similarity search.

    Uses sentence-transformers for local embedding generation without API calls.
    Supports multiple embedding models with different tradeoffs:
    - all-MiniLM-L6-v2: Fast, 384-dim, good quality (default)
    - all-mpnet-base-v2: Higher quality, 768-dim, slower
    - paraphrase-MiniLM-L3-v2: Very fast, 384-dim, lightweight
    """

    # Available embedding models with characteristics
    EMBEDDING_MODELS = {
        "all-MiniLM-L6-v2": EmbeddingConfig(
            model_name="all-MiniLM-L6-v2",
            dimension=384,
            max_sequence_length=256,
            normalize=True
        ),
        "all-mpnet-base-v2": EmbeddingConfig(
            model_name="all-mpnet-base-v2",
            dimension=768,
            max_sequence_length=384,
            normalize=True
        ),
        "paraphrase-MiniLM-L3-v2": EmbeddingConfig(
            model_name="paraphrase-MiniLM-L3-v2",
            dimension=384,
            max_sequence_length=128,
            normalize=True
        ),
    }

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        cache_dir: str = ".embeddings_cache",
        use_gpu: bool = True
    ):
        """Initialize offline embeddings.

        Args:
            model_name: Name of sentence-transformer model
            cache_dir: Directory for caching embeddings
            use_gpu: Use GPU acceleration if available
        """
        self.model_name = model_name
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.use_gpu = use_gpu

        # Get model config
        self.config = self.EMBEDDING_MODELS.get(
            model_name,
            self.EMBEDDING_MODELS["all-MiniLM-L6-v2"]
        )

        # Initialize model (lazy loading)
        self.model = None
        self.model_loaded = False

        # Embedding cache
        self.embedding_cache: Dict[str, List[float]] = {}
        self._load_embedding_cache()

        logger.info(f"OfflineEmbeddings initialized with model: {model_name}")

    def _load_model(self):
        """Lazy load the sentence-transformer model."""
        if self.model_loaded:
            return

        try:
            from sentence_transformers import SentenceTransformer

            # Set device
            device = None
            if self.use_gpu:
                try:
                    import torch
                    if torch.cuda.is_available():
                        device = 'cuda'
                    elif torch.backends.mps.is_available():
                        device = 'mps'  # Apple Silicon
                except ImportError:
                    pass

            # Load model
            logger.info(f"Loading embedding model: {self.model_name} (device: {device or 'cpu'})")
            self.model = SentenceTransformer(self.model_name, device=device)
            self.model_loaded = True
            logger.info(f"Embedding model loaded successfully")

        except ImportError:
            logger.warning(
                "sentence-transformers not installed. "
                "Install with: pip install sentence-transformers"
            )
            self.model = None
            self.model_loaded = False
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.model = None
            self.model_loaded = False

    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text.

        Args:
            text: Input text

        Returns:
            Embedding vector or None if model unavailable
        """
        if not text or not text.strip():
            return None

        # Check cache
        cache_key = self._get_cache_key(text)
        if cache_key in self.embedding_cache:
            return self.embedding_cache[cache_key]

        # Load model if needed
        self._load_model()

        if self.model is None:
            # Fallback: use simple TF-IDF-like embedding
            return self._fallback_embedding(text)

        try:
            # Generate embedding
            embedding = self.model.encode(
                text,
                normalize_embeddings=self.config.normalize,
                show_progress_bar=False
            )

            # Convert to list
            embedding_list = embedding.tolist()

            # Cache the embedding
            self.embedding_cache[cache_key] = embedding_list
            self._save_embedding_to_cache(cache_key, embedding_list)

            return embedding_list

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return self._fallback_embedding(text)

    def generate_batch_embeddings(
        self,
        texts: List[str],
        batch_size: int = 32
    ) -> List[Optional[List[float]]]:
        """Generate embeddings for multiple texts efficiently.

        Args:
            texts: List of input texts
            batch_size: Batch size for processing

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        # Load model if needed
        self._load_model()

        if self.model is None:
            # Fallback to individual processing
            return [self.generate_embedding(text) for text in texts]

        try:
            # Filter out cached embeddings
            uncached_indices = []
            uncached_texts = []
            results = [None] * len(texts)

            for i, text in enumerate(texts):
                if not text or not text.strip():
                    continue

                cache_key = self._get_cache_key(text)
                if cache_key in self.embedding_cache:
                    results[i] = self.embedding_cache[cache_key]
                else:
                    uncached_indices.append(i)
                    uncached_texts.append(text)

            # Generate embeddings for uncached texts
            if uncached_texts:
                embeddings = self.model.encode(
                    uncached_texts,
                    batch_size=batch_size,
                    normalize_embeddings=self.config.normalize,
                    show_progress_bar=False
                )

                # Store results
                for idx, embedding in zip(uncached_indices, embeddings):
                    embedding_list = embedding.tolist()
                    results[idx] = embedding_list

                    # Cache the embedding
                    text = texts[idx]
                    cache_key = self._get_cache_key(text)
                    self.embedding_cache[cache_key] = embedding_list
                    self._save_embedding_to_cache(cache_key, embedding_list)

            return results

        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            # Fallback to individual processing
            return [self.generate_embedding(text) for text in texts]

    def find_similar(
        self,
        query_text: str,
        candidates: List[Dict[str, Any]],
        text_field: str = "text",
        top_k: int = 5,
        threshold: float = 0.0
    ) -> List[SimilarityResult]:
        """Find most similar candidates to query text.

        Args:
            query_text: Query text
            candidates: List of candidate dictionaries
            text_field: Field name containing text to compare
            top_k: Number of top results to return
            threshold: Minimum similarity threshold (0-1)

        Returns:
            List of SimilarityResult objects sorted by score (descending)
        """
        if not query_text or not candidates:
            return []

        # Generate query embedding
        query_embedding = self.generate_embedding(query_text)
        if query_embedding is None:
            return []

        # Generate embeddings for candidates
        candidate_texts = [c.get(text_field, "") for c in candidates]
        candidate_embeddings = self.generate_batch_embeddings(candidate_texts)

        # Calculate similarities
        results = []
        for i, (candidate, embedding) in enumerate(zip(candidates, candidate_embeddings)):
            if embedding is None:
                continue

            # Calculate cosine similarity
            similarity = self._cosine_similarity(query_embedding, embedding)

            if similarity >= threshold:
                results.append(SimilarityResult(
                    incident_id=candidate.get('incident_id', f'candidate_{i}'),
                    score=similarity,
                    data=candidate,
                    embedding=embedding
                ))

        # Sort by score (descending)
        results.sort(key=lambda x: x.score, reverse=True)

        # Return top k
        return results[:top_k]

    def build_incident_index(
        self,
        incidents: List[Dict[str, Any]],
        text_fields: Optional[List[str]] = None
    ) -> Dict[str, List[float]]:
        """Build embedding index for incidents.

        Args:
            incidents: List of incident dictionaries
            text_fields: Fields to include in embedding (defaults to common fields)

        Returns:
            Dictionary mapping incident_id to embedding
        """
        if text_fields is None:
            text_fields = ['title', 'description', 'root_cause', 'affected_services']

        index = {}

        for incident in incidents:
            incident_id = incident.get('incident_id')
            if not incident_id:
                continue

            # Combine relevant text fields
            text_parts = []
            for field in text_fields:
                value = incident.get(field)
                if value:
                    if isinstance(value, list):
                        text_parts.append(' '.join(str(v) for v in value))
                    else:
                        text_parts.append(str(value))

            combined_text = ' '.join(text_parts)

            # Generate embedding
            embedding = self.generate_embedding(combined_text)
            if embedding:
                index[incident_id] = embedding

        logger.info(f"Built embedding index for {len(index)} incidents")
        return index

    def cluster_incidents(
        self,
        incidents: List[Dict[str, Any]],
        similarity_threshold: float = 0.7
    ) -> List[List[str]]:
        """Cluster similar incidents together.

        Args:
            incidents: List of incident dictionaries
            similarity_threshold: Minimum similarity to group incidents

        Returns:
            List of clusters (each cluster is a list of incident_ids)
        """
        # Build index
        index = self.build_incident_index(incidents)
        incident_ids = list(index.keys())

        if len(incident_ids) < 2:
            return [[iid] for iid in incident_ids]

        # Simple clustering: group incidents above threshold
        clusters = []
        clustered = set()

        for i, incident_id_a in enumerate(incident_ids):
            if incident_id_a in clustered:
                continue

            # Start new cluster
            cluster = [incident_id_a]
            clustered.add(incident_id_a)

            # Find similar incidents
            embedding_a = index[incident_id_a]

            for j in range(i + 1, len(incident_ids)):
                incident_id_b = incident_ids[j]
                if incident_id_b in clustered:
                    continue

                embedding_b = index[incident_id_b]
                similarity = self._cosine_similarity(embedding_a, embedding_b)

                if similarity >= similarity_threshold:
                    cluster.append(incident_id_b)
                    clustered.add(incident_id_b)

            clusters.append(cluster)

        logger.info(f"Clustered {len(incident_ids)} incidents into {len(clusters)} groups")
        return clusters

    def _cosine_similarity(self, vec_a: List[float], vec_b: List[float]) -> float:
        """Calculate cosine similarity between two vectors.

        Args:
            vec_a: First vector
            vec_b: Second vector

        Returns:
            Similarity score (0-1)
        """
        if len(vec_a) != len(vec_b):
            return 0.0

        # Convert to numpy for efficiency
        a = np.array(vec_a)
        b = np.array(vec_b)

        # Cosine similarity
        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)

        if norm_a == 0 or norm_b == 0:
            return 0.0

        similarity = dot_product / (norm_a * norm_b)

        # Clamp to [0, 1]
        return max(0.0, min(1.0, float(similarity)))

    def _fallback_embedding(self, text: str) -> List[float]:
        """Generate simple fallback embedding when model unavailable.

        Uses TF-IDF-like approach with character n-grams.

        Args:
            text: Input text

        Returns:
            Fixed-size embedding vector
        """
        # Simple character-based embedding
        embedding_size = self.config.dimension

        # Normalize text
        text = text.lower()

        # Create simple hash-based embedding
        embedding = [0.0] * embedding_size

        # Character n-grams (trigrams)
        for i in range(len(text) - 2):
            trigram = text[i:i+3]
            # Hash to embedding dimension
            idx = hash(trigram) % embedding_size
            embedding[idx] += 1.0

        # Normalize
        magnitude = sum(x * x for x in embedding) ** 0.5
        if magnitude > 0:
            embedding = [x / magnitude for x in embedding]

        return embedding

    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text.

        Args:
            text: Input text

        Returns:
            Cache key
        """
        import hashlib
        return hashlib.sha256(text.encode()).hexdigest()

    def _load_embedding_cache(self):
        """Load embedding cache from disk."""
        cache_file = self.cache_dir / f"embeddings_{self.model_name.replace('/', '_')}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    self.embedding_cache = json.load(f)
                logger.info(f"Loaded {len(self.embedding_cache)} cached embeddings")
            except Exception as e:
                logger.warning(f"Failed to load embedding cache: {e}")

    def _save_embedding_to_cache(self, cache_key: str, embedding: List[float]):
        """Save individual embedding to cache file.

        Args:
            cache_key: Cache key
            embedding: Embedding vector
        """
        cache_file = self.cache_dir / f"embeddings_{self.model_name.replace('/', '_')}.json"

        try:
            # Load existing cache
            if cache_file.exists():
                with open(cache_file, 'r') as f:
                    cache = json.load(f)
            else:
                cache = {}

            # Add new embedding
            cache[cache_key] = embedding

            # Save
            with open(cache_file, 'w') as f:
                json.dump(cache, f)

        except Exception as e:
            logger.warning(f"Failed to save embedding to cache: {e}")

    def clear_cache(self):
        """Clear embedding cache."""
        self.embedding_cache.clear()
        cache_file = self.cache_dir / f"embeddings_{self.model_name.replace('/', '_')}.json"
        if cache_file.exists():
            cache_file.unlink()
        logger.info("Cleared embedding cache")

    def get_stats(self) -> Dict[str, Any]:
        """Get embedding statistics.

        Returns:
            Dictionary with statistics
        """
        return {
            'model_name': self.model_name,
            'model_loaded': self.model_loaded,
            'dimension': self.config.dimension,
            'cached_embeddings': len(self.embedding_cache),
            'max_sequence_length': self.config.max_sequence_length,
            'normalize': self.config.normalize
        }
