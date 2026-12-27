# NovaFind API Overview

Base URL for local development: `http://127.0.0.1:8000`

Interactive API documentation: `http://127.0.0.1:8000/docs`

This file summarizes the endpoints currently integrated by the frontend. The live FastAPI OpenAPI schema is authoritative for exact request and response models.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Check backend health |
| POST | `/api/search/` | Search the product catalog |
| GET | `/api/recommendations/product/{product_id}` | Similar products |
| GET | `/api/recommendations/personalized/{visitor_id}` | Visitor-specific recommendations |
| GET | `/api/wishlist/{visitor_id}` | Get wishlist |
| POST | `/api/wishlist/` | Add wishlist item |
| DELETE | `/api/wishlist/{visitor_id}/{product_id}` | Remove wishlist item |
| POST | `/api/events/` | Record visitor event |
| GET | `/api/analytics/overview` | Analytics overview |

## Search

`POST /api/search/`

Example conceptual request:

```json
{
  "query": "wireless headphones",
  "top_k": 10,
  "visitor_id": "visitor-example"
}
```

The frontend integration reads product results from `response.results`.

## Product recommendations

`GET /api/recommendations/product/{product_id}?top_k=8`

Returns products similar to the requested product. Confirm the response envelope in Swagger UI.

## Personalized recommendations

`GET /api/recommendations/personalized/{visitor_id}?top_k=10`

The frontend integration reads `results` and may read `personalization_active`.

## Wishlist

- `GET /api/wishlist/{visitor_id}`
- `POST /api/wishlist/`
- `DELETE /api/wishlist/{visitor_id}/{product_id}`

The frontend supports wishlist response arrays named `results`, `products`, `wishlist`, or `items`, and product ID lists where applicable. Confirm the actual response schema in the backend.

## Event tracking

`POST /api/events/`

Conceptual event payload used by the frontend integration:

```json
{
  "visitor_id": "visitor-example",
  "event_type": "product_view",
  "product_id": "product-example",
  "category": "Electronics"
}
```

Use only event types accepted by the backend model.

## Analytics

`GET /api/analytics/overview`

Optional query parameter: `visitor_id`.

Analytics fields used by the current dashboard include:

- `total_events`
- `total_searches`
- `total_product_views`
- `recommendation_clicks`
- `wishlist_count`
- `top_queries`
- `category_distribution`

## Error handling

The frontend API client extracts an error message from `response.data.detail` when available. Clients should handle non-2xx responses and network timeouts.
