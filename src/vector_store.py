"""Vector store with FAISS and Redis caching."""
import logging
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np
import faiss
import redis
from langchain.schema import Document
from langchain_openai import OpenAIEmbeddings
from sentence_transformers import SentenceTransformer
from src.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """FAISS-based vector store with Redis caching."""
    
    def __init__(
        self,
        embedding_model: str = None,
        use_openai: bool = True,
        dimension: int = 1536,
        index_path: Optional[str] = None,
        enable_cache: bool = True
    ):
        """Initialize vector store."""
        self.embedding_model = embedding_model or settings.embedding_model
        self.use_openai = use_openai
        self.dimension = dimension
        self.index_path = index_path or settings.faiss_index_path
        self.enable_cache = enable_cache
        
        # Initialize embeddings
        if use_openai:
            self.embeddings = OpenAIEmbeddings(
                model=self.embedding_model,
                openai_api_key=settings.openai_api_key
            )
            self.dimension = 1536
        else:
            self.embeddings = SentenceTransformer(self.embedding_model)
            self.dimension = self.embeddings.get_sentence_embedding_dimension()
        
        # Initialize Redis cache
        if self.enable_cache:
            try:
                self.redis_client = redis.Redis(
                    host=settings.redis_host,
                    port=settings.redis_port,
                    db=settings.redis_db,
                    password=settings.redis_password,
                    decode_responses=False
                )
                self.redis_client.ping()
                logger.info("Redis cache connected")
            except Exception as e:
                logger.warning(f"Redis cache not available: {e}")
                self.redis_client = None
                self.enable_cache = False
        else:
            self.redis_client = None
        
        # Initialize FAISS index
        self.index: Optional[faiss.Index] = None
        self.documents: List[Document] = []
        self.metadata_store: List[Dict[str, Any]] = []
        
        # Load existing index if available
        if self.index_path and Path(f"{self.index_path}.index").exists():
            self.load(self.index_path)
        else:
            self.index = faiss.IndexFlatL2(self.dimension)
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for embedding."""
        import hashlib
        return f"embedding:{hashlib.md5(text.encode()).hexdigest()}"
    
    def _get_embedding_cached(self, text: str) -> List[float]:
        """Get embedding with caching."""
        if self.enable_cache and self.redis_client:
            cache_key = self._get_cache_key(text)
            cached = self.redis_client.get(cache_key)
            if cached:
                return pickle.loads(cached)
        
        # Generate embedding
        if self.use_openai:
            embedding = self.embeddings.embed_query(text)
        else:
            embedding = self.embeddings.encode([text])[0].tolist()
        
        # Cache it
        if self.enable_cache and self.redis_client:
            cache_key = self._get_cache_key(text)
            self.redis_client.setex(
                cache_key,
                3600 * 24,  # 24 hours
                pickle.dumps(embedding)
            )
        
        return embedding
    
    def add_documents(self, documents: List[Document]) -> None:
        """Add documents to vector store."""
        if not documents:
            return
        
        logger.info(f"Adding {len(documents)} documents to vector store")
        
        # Generate embeddings (with caching)
        texts = [doc.page_content for doc in documents]
        embeddings_list = [self._get_embedding_cached(text) for text in texts]
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings_list).astype("float32")
        
        # Add to FAISS index
        if self.index.ntotal == 0:
            self.index = faiss.IndexFlatL2(self.dimension)
        
        self.index.add(embeddings_array)
        
        # Store documents and metadata
        self.documents.extend(documents)
        self.metadata_store.extend([doc.metadata for doc in documents])
        
        logger.info(f"Vector store now contains {self.index.ntotal} vectors")
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """Perform similarity search."""
        if self.index.ntotal == 0:
            return []
        
        # Generate query embedding (cached)
        query_embedding = self._get_embedding_cached(query)
        query_vector = np.array([query_embedding]).astype("float32")
        
        # Search
        k = min(k, self.index.ntotal)
        distances, indices = self.index.search(query_vector, k)
        
        # Retrieve documents
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(self.documents):
                doc = self.documents[idx]
                
                # Apply metadata filter
                if filter_metadata:
                    if all(doc.metadata.get(k) == v for k, v in filter_metadata.items()):
                        results.append((doc, float(distance)))
                else:
                    results.append((doc, float(distance)))
        
        # Sort by distance
        results.sort(key=lambda x: x[1])
        return [doc for doc, _ in results]
    
    def save(self, path: str = None) -> None:
        """Save index to disk."""
        save_path = path or self.index_path
        logger.info(f"Saving vector store to {save_path}")
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        
        faiss.write_index(self.index, f"{save_path}.index")
        with open(f"{save_path}.docs", "wb") as f:
            pickle.dump({"documents": self.documents, "metadata": self.metadata_store}, f)
    
    def load(self, path: str = None) -> None:
        """Load index from disk."""
        load_path = path or self.index_path
        logger.info(f"Loading vector store from {load_path}")
        
        self.index = faiss.read_index(f"{load_path}.index")
        with open(f"{load_path}.docs", "rb") as f:
            data = pickle.load(f)
            self.documents = data["documents"]
            self.metadata_store = data["metadata"]
        
        logger.info(f"Loaded {len(self.documents)} documents")

