"""Semantic search engine."""
import logging
import time
from typing import List, Dict, Any, Optional
from src.vector_store import VectorStore
from src.database import SessionLocal
from src.models import SearchQuery

logger = logging.getLogger(__name__)


class SemanticSearchEngine:
    """Semantic search engine with metadata filtering."""
    
    def __init__(self):
        """Initialize search engine."""
        self.vector_store = VectorStore()
    
    def search(
        self,
        query: str,
        k: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Perform semantic search.
        
        Args:
            query: Search query
            k: Number of results
            filter_metadata: Metadata filters
            user_id: User ID for logging
            
        Returns:
            Search results with metadata
        """
        start_time = time.time()
        
        try:
            # Perform search
            results = self.vector_store.similarity_search(
                query=query,
                k=k,
                filter_metadata=filter_metadata
            )
            
            # Format results
            formatted_results = []
            for idx, doc in enumerate(results):
                formatted_results.append({
                    "rank": idx + 1,
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "Unknown"),
                    "source_type": doc.metadata.get("source_type", "unknown"),
                    "metadata": doc.metadata
                })
            
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # Log query
            self._log_query(query, user_id, len(results), response_time_ms)
            
            return {
                "query": query,
                "results": formatted_results,
                "count": len(results),
                "response_time_ms": response_time_ms
            }
            
        except Exception as e:
            logger.error(f"Error during search: {e}")
            raise
    
    def _log_query(
        self,
        query: str,
        user_id: Optional[int],
        results_count: int,
        response_time_ms: int
    ) -> None:
        """Log search query for analytics."""
        try:
            db = SessionLocal()
            search_query = SearchQuery(
                query=query,
                user_id=user_id,
                results_count=results_count,
                response_time_ms=response_time_ms
            )
            db.add(search_query)
            db.commit()
        except Exception as e:
            logger.warning(f"Error logging query: {e}")
        finally:
            db.close()

