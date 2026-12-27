
import sys
from pathlib import Path
from threading import Lock

# ==========================================
# PROJECT PATH
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.search.cross_encoder_reranker import CrossEncoderSearchEngine


# ==========================================
# SEARCH SERVICE
# ==========================================

class SearchService:
    """
    Production-facing search service.

    Pipeline:
    Hybrid retrieval -> Candidate selection -> Cross-Encoder reranking
    """

    def __init__(self):
        self.engine = CrossEncoderSearchEngine()
        self.search_lock = Lock()

    def search_products(
        self,
        query: str,
        top_k: int = 10
    ):
        candidate_k = min(
            100,
            max(30, top_k * 3)
        )

        # Protect shared model inference from concurrent calls.
        with self.search_lock:
            results = self.engine.search(
                query=query,
                top_k=top_k,
                candidate_k=candidate_k
            )

        return results


# ==========================================
# LAZY SINGLETON
# ==========================================

search_service = None
_service_lock = Lock()


def get_search_service():
    global search_service

    if search_service is None:
        with _service_lock:
            if search_service is None:
                search_service = SearchService()

    return search_service
