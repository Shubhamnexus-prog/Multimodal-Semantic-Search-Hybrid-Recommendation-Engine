
from fastapi import APIRouter, HTTPException, Query

from app.database import get_recent_activity
from app.services.recommendation_service import (
    get_recommendation_service
)

router = APIRouter(
    prefix="/api/recommendations",
    tags=["Advanced Recommendations"]
)


@router.get("/product/{product_id}")
def get_similar_products(
    product_id: str,
    top_k: int = Query(default=8, ge=1, le=30)
):
    try:
        service = get_recommendation_service()

        product = service.get_product(product_id)

        if product is None:
            raise HTTPException(
                status_code=404,
                detail="Product not found."
            )

        results = service.recommend_for_product(
            product_id=product_id,
            top_k=top_k
        )

        return {
            "success": True,
            "product_id": product_id,
            "total_results": len(results),
            "results": results
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Recommendation failed: {str(error)}"
        )


@router.get("/personalized/{visitor_id}")
def get_personalized_recommendations(
    visitor_id: str,
    top_k: int = Query(default=10, ge=1, le=30)
):
    try:
        activity = get_recent_activity(
            visitor_id,
            limit=100
        )

        service = get_recommendation_service()

        results = service.recommend_for_user(
            visitor_id=visitor_id,
            activity=activity,
            top_k=top_k
        )

        return {
            "success": True,
            "visitor_id": visitor_id,
            "total_results": len(results),
            "personalization_active": len(activity) > 0,
            "results": results
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Personalized recommendation failed: {str(error)}"
        )
