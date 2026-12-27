
from fastapi import APIRouter, HTTPException

from app.database import (
    add_to_wishlist,
    remove_from_wishlist,
    get_wishlist_ids,
    log_event
)
from app.models.schemas import WishlistRequest
from app.services.recommendation_service import (
    get_recommendation_service
)

router = APIRouter(
    prefix="/api/wishlist",
    tags=["Persistent Wishlist"]
)


@router.get("/{visitor_id}")
def get_user_wishlist(visitor_id: str):
    try:
        saved_items = get_wishlist_ids(visitor_id)
        service = get_recommendation_service()

        products = service.get_products_by_ids([
            item["product_id"] for item in saved_items
        ])

        saved_dates = {
            item["product_id"]: item["created_at"]
            for item in saved_items
        }

        results = []

        for product in products:
            product_id = str(product.get("product_id"))

            results.append({
                **product,
                "saved_at": saved_dates.get(product_id)
            })

        return {
            "success": True,
            "visitor_id": visitor_id,
            "total_results": len(results),
            "results": results
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to load wishlist: {str(error)}"
        )


@router.post("/")
def save_wishlist_item(request: WishlistRequest):
    try:
        service = get_recommendation_service()

        product = service.get_product(request.product_id)

        if product is None:
            raise HTTPException(
                status_code=404,
                detail="Product not found."
            )

        add_to_wishlist(
            request.visitor_id,
            request.product_id
        )

        log_event(
            visitor_id=request.visitor_id,
            event_type="wishlist_add",
            product_id=request.product_id,
            category=str(product.get("category_path", ""))
        )

        return {
            "success": True,
            "message": "Product saved to wishlist.",
            "product_id": request.product_id
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to save product: {str(error)}"
        )


@router.delete("/{visitor_id}/{product_id}")
def delete_wishlist_item(visitor_id: str, product_id: str):
    try:
        remove_from_wishlist(visitor_id, product_id)

        log_event(
            visitor_id=visitor_id,
            event_type="wishlist_remove",
            product_id=product_id
        )

        return {
            "success": True,
            "message": "Product removed from wishlist."
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to remove product: {str(error)}"
        )
