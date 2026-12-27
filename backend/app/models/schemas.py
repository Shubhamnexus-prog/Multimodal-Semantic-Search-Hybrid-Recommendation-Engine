
from typing import Optional, List

from pydantic import BaseModel, Field


# =====================================================
# PRODUCT SEARCH
# =====================================================

class SearchRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=500
    )

    top_k: int = Field(
        default=10,
        ge=1,
        le=50
    )

    visitor_id: Optional[str] = None


class ProductResult(BaseModel):
    product_id: str
    title: str

    brand: Optional[str] = None
    category: Optional[str] = None

    price_usd: Optional[float] = None
    price_inr: Optional[float] = None

    rating: Optional[float] = None
    rating_count: Optional[int] = None

    image_url: Optional[str] = None
    image_path: Optional[str] = None

    # Hybrid retrieval
    tfidf_score: Optional[float] = None
    bm25_score: Optional[float] = None
    semantic_score: Optional[float] = None
    hybrid_score: Optional[float] = None

    # Multimodal CLIP
    clip_score: Optional[float] = None
    hybrid_rank: Optional[int] = None
    clip_rank: Optional[int] = None
    hybrid_rrf_score: Optional[float] = None
    clip_rrf_score: Optional[float] = None
    final_score: Optional[float] = None

    # Cross-Encoder
    cross_encoder_score: Optional[float] = None
    rerank_rank: Optional[int] = None
    ranking_method: Optional[str] = None

    detected_intent: Optional[str] = None


class SearchResponse(BaseModel):
    success: bool
    query: str
    total_results: int
    results: List[ProductResult]


# =====================================================
# WISHLIST
# =====================================================

class WishlistRequest(BaseModel):
    visitor_id: str
    product_id: str


# =====================================================
# USER EVENTS
# =====================================================

class EventRequest(BaseModel):
    visitor_id: str
    event_type: str
    product_id: Optional[str] = None
    query: Optional[str] = None
    category: Optional[str] = None


# =====================================================
# RECOMMENDATIONS
# =====================================================

class RecommendationResponse(BaseModel):
    success: bool
    visitor_id: str
    product_id: Optional[str] = None
    total_results: int
    results: List[ProductResult]


# =====================================================
# ANALYTICS
# =====================================================

class AnalyticsResponse(BaseModel):
    success: bool
    total_events: int
    total_searches: int
    total_product_views: int
    recommendation_clicks: int
    wishlist_count: int
    top_queries: list = []
    category_distribution: list = []
