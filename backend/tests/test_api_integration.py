
def test_search_and_product_recommendations(client, visitor_id):
    # 1. Search products
    search_response = client.post(
        "/api/search/",
        json={
            "query": "books",
            "top_k": 5,
            "visitor_id": visitor_id
        }
    )

    assert search_response.status_code == 200

    search_data = search_response.json()

    assert search_data["success"] is True
    assert "results" in search_data
    assert search_data["total_results"] >= 0

    # A product is required for the remaining workflow.
    assert len(search_data["results"]) > 0, "Search returned no products"

    product_id = search_data["results"][0]["product_id"]

    # 2. Product recommendations
    recommendation_response = client.get(
        f"/api/recommendations/product/{product_id}?top_k=5"
    )

    assert recommendation_response.status_code == 200
    assert recommendation_response.json()["success"] is True

    # 3. Personalized recommendations
    personalized_response = client.get(
        f"/api/recommendations/personalized/{visitor_id}?top_k=5"
    )

    assert personalized_response.status_code == 200

    personalized_data = personalized_response.json()

    assert personalized_data["success"] is True
    assert personalized_data["personalization_active"] is True

    # 4. Add product to wishlist
    add_response = client.post(
        "/api/wishlist/",
        json={
            "visitor_id": visitor_id,
            "product_id": product_id
        }
    )

    assert add_response.status_code == 200
    assert add_response.json()["success"] is True

    # 5. Fetch wishlist
    wishlist_response = client.get(
        f"/api/wishlist/{visitor_id}"
    )

    assert wishlist_response.status_code == 200

    wishlist_data = wishlist_response.json()

    assert wishlist_data["success"] is True
    assert wishlist_data["total_results"] >= 1

    saved_ids = [
        item["product_id"]
        for item in wishlist_data["results"]
    ]

    assert product_id in saved_ids

    # 6. Track product view event
    event_response = client.post(
        "/api/events/",
        json={
            "visitor_id": visitor_id,
            "event_type": "product_view",
            "product_id": product_id
        }
    )

    assert event_response.status_code == 200
    assert event_response.json()["success"] is True

    # 7. Fetch visitor analytics
    analytics_response = client.get(
        "/api/analytics/overview",
        params={"visitor_id": visitor_id}
    )

    assert analytics_response.status_code == 200

    analytics_data = analytics_response.json()

    assert analytics_data["success"] is True
    assert analytics_data["total_searches"] >= 1
    assert analytics_data["total_product_views"] >= 1

    # 8. Remove product from wishlist
    delete_response = client.delete(
        f"/api/wishlist/{visitor_id}/{product_id}"
    )

    assert delete_response.status_code == 200
    assert delete_response.json()["success"] is True

    # 9. Verify wishlist removal
    final_wishlist = client.get(
        f"/api/wishlist/{visitor_id}"
    )

    assert final_wishlist.status_code == 200

    remaining_ids = [
        item["product_id"]
        for item in final_wishlist.json()["results"]
    ]

    assert product_id not in remaining_ids


def test_search_validation(client):
    # Empty query should be rejected
    response = client.post(
        "/api/search/",
        json={
            "query": "",
            "top_k": 5
        }
    )

    assert response.status_code == 422


def test_invalid_event_validation(client, visitor_id):
    response = client.post(
        "/api/events/",
        json={
            "visitor_id": visitor_id,
            "event_type": "invalid_event_type"
        }
    )

    assert response.status_code in (400, 422)
