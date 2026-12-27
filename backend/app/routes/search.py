
from fastapi import APIRouter, HTTPException

from app.models.schemas import SearchRequest, SearchResponse
from app.services.search_service import get_search_service
from app.database import log_event

router = APIRouter(
    prefix="/api/search",
    tags=["Product Search"]
)


@router.post("/", response_model=SearchResponse)
def search_products(request: SearchRequest):
    try:
        service = get_search_service()

        results = service.search_products(
            query=request.query,
            top_k=request.top_k
        )

        visitor_id = getattr(request, "visitor_id", None)

        if visitor_id:
            log_event(
                visitor_id=visitor_id,
                event_type="search",
                query=request.query
            )

        return {
            "success": True,
            "query": request.query,
            "total_results": len(results),
            "results": results
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Product search failed: {str(error)}"
        )
