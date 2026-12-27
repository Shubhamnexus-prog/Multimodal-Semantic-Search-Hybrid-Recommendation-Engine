
from fastapi import APIRouter, HTTPException

from app.database import log_event
from app.models.schemas import EventRequest
from app.services.recommendation_service import (
    get_recommendation_service
)

router = APIRouter(
    prefix="/api/events",
    tags=["User Activity"]
)

# Supported user activity events
ALLOWED_EVENTS = {
    "product_view",
    "product_click",
    "recommendation_click",
}


@router.post("/")
def track_event(request: EventRequest):

    # Validate event type
    if request.event_type not in ALLOWED_EVENTS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported event type: {request.event_type}. "
                f"Allowed events: {sorted(ALLOWED_EVENTS)}"
            )
        )

    try:
        category = request.category

        # Validate product when product_id is provided
        if request.product_id:
            service = get_recommendation_service()

            product = service.get_product(request.product_id)

            if product is None:
                raise HTTPException(
                    status_code=404,
                    detail="Product not found."
                )

            category = (
                request.category
                or str(product.get("category_path", ""))
            )

        # Save event without modifying existing database records
        log_event(
            visitor_id=request.visitor_id,
            event_type=request.event_type,
            product_id=request.product_id,
            query=request.query,
            category=category
        )

        return {
            "success": True,
            "message": "User activity recorded.",
            "event_type": request.event_type
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to track activity: {str(error)}"
        )
