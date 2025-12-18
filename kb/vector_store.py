"""
Knowledge Base Vector Store - ChromaDB Implementation

Uses ChromaDB with OpenAI embeddings for semantic search.

DESIGN PRINCIPLES:
- KB failure must NEVER crash the system
- KB absence must fallback gracefully
- KB is an optimization, not a dependency
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import os
import logging

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load .env file if it exists
except ImportError:
    pass  # dotenv not installed, that's okay

logger = logging.getLogger(__name__)

# ============================================================================
# DEPENDENCY CHECKS
# ============================================================================

CHROMADB_AVAILABLE = False
OPENAI_AVAILABLE = False
_openai_client = None

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    logger.warning("ChromaDB not available. Install with: pip install chromadb")

try:
    from openai import OpenAI
    if os.environ.get("OPENAI_API_KEY"):
        _openai_client = OpenAI()
        OPENAI_AVAILABLE = True
    else:
        logger.warning("OPENAI_API_KEY not set. KB search will use fallback.")
except ImportError:
    logger.warning("OpenAI not available. Install with: pip install openai")


# ============================================================================
# CONFIDENCE THRESHOLDS
# ============================================================================

HIGH_CONFIDENCE_THRESHOLD = 0.7
MEDIUM_CONFIDENCE_THRESHOLD = 0.4


# ============================================================================
# EMBEDDING GENERATION
# ============================================================================

def _generate_embedding(text: str) -> Optional[List[float]]:
    """
    Generate OpenAI embedding for a single text.
    
    Args:
        text: Text to embed
        
    Returns:
        Embedding vector or None if unavailable
    """
    if not OPENAI_AVAILABLE or not _openai_client:
        return None
    
    try:
        model = os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
        response = _openai_client.embeddings.create(
            model=model,
            input=[text]
        )
        return response.data[0].embedding
    except Exception as e:
        logger.warning(f"Failed to generate embedding: {e}")
        return None


# ============================================================================
# VECTOR STORE CLASS
# ============================================================================

class KBVectorStore:
    """
    Knowledge Base Vector Store using ChromaDB.
    
    Provides semantic search over knowledge base articles using
    OpenAI embeddings stored in ChromaDB.
    """
    
    def __init__(
        self,
        collection_name: str = "itam_itsm_kb",
        persist_directory: str = "./chroma_db"
    ):
        """
        Initialize the ChromaDB vector store.
        
        Args:
            collection_name: Name of ChromaDB collection
            persist_directory: Directory where ChromaDB persists data
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        self._initialized = False
        self._client = None
        self._collection = None
        
        if not CHROMADB_AVAILABLE:
            logger.warning("ChromaDB not available. KB will not function.")
            return
        
        try:
            # Initialize ChromaDB client
            self._client = chromadb.PersistentClient(path=persist_directory)
            
            # Try to get collection (may not exist if not ingested yet)
            try:
                self._collection = self._client.get_collection(name=collection_name)
                self._initialized = True
                logger.info(f"Loaded ChromaDB collection '{collection_name}' with {self._collection.count()} documents")
            except Exception:
                logger.warning(f"Collection '{collection_name}' not found. Run ingestion script first.")
                self._initialized = False
                
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            self._initialized = False
    
    def search(
        self,
        query: str,
        top_k: int = 3,
        min_confidence: float = 0.0
    ) -> List[Tuple[Dict[str, Any], float]]:
        """
        Search for relevant KB articles using semantic similarity.
        
        Args:
            query: User's search query
            top_k: Maximum number of results to return
            min_confidence: Minimum confidence threshold (0.0-1.0)
            
        Returns:
            List of (article_dict, confidence_score) tuples, sorted by score descending.
            Article dict contains: id, title, content, section_path, metadata
        """
        if not self._initialized or not self._collection:
            logger.warning("KB not initialized. Returning empty results.")
            return []
        
        if not query or not query.strip():
            return []
        
        try:
            # Generate query embedding
            query_embedding = _generate_embedding(query)
            if not query_embedding:
                logger.warning("Failed to generate query embedding. Returning empty results.")
                return []
            
            # Search ChromaDB
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Convert results to article format
            articles = []
            
            if results['ids'] and len(results['ids'][0]) > 0:
                for i, doc_id in enumerate(results['ids'][0]):
                    # ChromaDB returns distances (lower is better)
                    # Convert distance to similarity score (0-1 scale)
                    distance = results['distances'][0][i]
                    
                    # Convert distance to similarity score
                    # ChromaDB uses cosine distance, so similarity = 1 - distance
                    # But we'll use a more intuitive scoring
                    similarity_score = max(0.0, min(1.0, 1.0 - distance))
                    
                    # Apply min_confidence filter
                    if similarity_score < min_confidence:
                        continue
                    
                    # Extract document and metadata
                    document = results['documents'][0][i]
                    metadata = results['metadatas'][0][i] if results['metadatas'] else {}
                    
                    # Parse document (title + content)
                    # Format: "Title\n\nContent"
                    parts = document.split('\n\n', 1)
                    if len(parts) == 2:
                        title = parts[0]
                        content = parts[1]
                    else:
                        title = metadata.get('title', 'Untitled')
                        content = document
                    
                    article = {
                        'id': doc_id,
                        'title': metadata.get('title', title),
                        'content': content,
                        'section_path': metadata.get('section_path', ''),
                        'metadata': metadata
                    }
                    
                    articles.append((article, similarity_score))
            
            # Sort by score descending
            articles.sort(key=lambda x: x[1], reverse=True)
            
            return articles
            
        except Exception as e:
            logger.error(f"Error searching KB: {e}")
            return []
    
    def get_by_id(self, article_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific article by ID.
        
        Args:
            article_id: The article ID to retrieve
            
        Returns:
            Article dict or None if not found
        """
        if not self._initialized or not self._collection:
            return None
        
        try:
            results = self._collection.get(
                ids=[article_id],
                include=['documents', 'metadatas']
            )
            
            if not results['ids'] or len(results['ids']) == 0:
                return None
            
            # Extract document and metadata
            document = results['documents'][0]
            metadata = results['metadatas'][0] if results['metadatas'] else {}
            
            # Parse document
            parts = document.split('\n\n', 1)
            if len(parts) == 2:
                title = parts[0]
                content = parts[1]
            else:
                title = metadata.get('title', 'Untitled')
                content = document
            
            return {
                'id': article_id,
                'title': metadata.get('title', title),
                'content': content,
                'section_path': metadata.get('section_path', ''),
                'metadata': metadata
            }
            
        except Exception as e:
            logger.error(f"Error retrieving article {article_id}: {e}")
            return None
    
    def is_available(self) -> bool:
        """
        Check if the KB is available and initialized.
        
        Returns:
            True if KB is ready to use
        """
        return self._initialized and self._collection is not None and self._collection.count() > 0
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the KB.
        
        Returns:
            Dict with KB statistics
        """
        if not self._initialized or not self._collection:
            return {
                'initialized': False,
                'document_count': 0
            }
        
        return {
            'initialized': True,
            'document_count': self._collection.count(),
            'collection_name': self.collection_name,
            'persist_directory': self.persist_directory
        }


# ============================================================================
# SINGLETON INSTANCE
# ============================================================================

# Global KB instance
_kb_instance: Optional[KBVectorStore] = None


def get_kb_store(
    collection_name: str = "itam_itsm_kb",
    persist_directory: str = "./chroma_db"
) -> KBVectorStore:
    """
    Get the singleton KB store instance.
    
    Args:
        collection_name: ChromaDB collection name
        persist_directory: ChromaDB persist directory
        
    Returns:
        KBVectorStore instance
    """
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = KBVectorStore(
            collection_name=collection_name,
            persist_directory=persist_directory
        )
    return _kb_instance


def reset_kb_store():
    """Reset the KB store (useful for testing)."""
    global _kb_instance
    _kb_instance = None
