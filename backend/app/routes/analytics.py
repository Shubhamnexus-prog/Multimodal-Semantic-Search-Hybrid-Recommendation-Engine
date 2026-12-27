
from typing import Optional

from fastapi import APIRouter, Query, HTTPException

from app.database import get_analytics

router = APIRouter(
    prefix="/api/analytics",
    tags=["Search Analytics"]
)


@router.get("/overview")
def analytics_overview(
    visitor_id: Optional[str] = Query(
        default=None,
        min_length=1,
        max_length=100
    )
):
    try:
        data = get_analytics(visitor_id)

        return {
            "success": True,
            **data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to fetch analytics: {str(error)}"
        )
