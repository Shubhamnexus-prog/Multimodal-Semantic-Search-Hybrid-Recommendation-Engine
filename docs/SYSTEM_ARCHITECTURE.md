# NovaFind — System Architecture

## 1. Purpose

This document describes the logical architecture of NovaFind, a hybrid multimodal product search and two-stage recommendation system.

The system has four major responsibilities:

1. Accept search and recommendation requests from the frontend.
2. Retrieve a candidate set using complementary product retrieval signals.
3. Rerank candidates to improve relevance.
4. Store and use visitor interactions for wishlist, personalization, and analytics features.

This is an architecture description, not a claim that every optional component is enabled in every local run. Confirm actual modules and configuration in the source code.

## 2. High-level architecture

```mermaid
flowchart TB
    USER[User / Browser]
    FRONTEND[React + Vite SPA]
    API[FastAPI Application]

    USER --> FRONTEND
    FRONTEND <-->|HTTP / JSON| API

    API --> SEARCH[Search Route / Service]
    API --> RECOMMEND[Recommendation Route / Service]
    API --> WISHLIST[Wishlist Routes]
    API --> EVENTS[Event Route]
    API --> ANALYTICS[Analytics Route]

    SEARCH --> RETRIEVAL[Retrieval Components]
    RETRIEVAL --> DATA[Product Dataset and Search Artifacts]
    RETRIEVAL --> RANK[Fusion and Reranking]
    RANK --> SEARCH

    RECOMMEND --> PROFILE[Visitor Activity Signals]
    RECOMMEND --> ITEMSIM[Product Similarity]
    RECOMMEND --> FALLBACK[Cold-start Fallback]
    ITEMSIM --> DATA
    FALLBACK --> DATA

    WISHLIST --> SQLITE[(SQLite)]
    EVENTS --> SQLITE
    ANALYTICS --> SQLITE
    PROFILE --> SQLITE
```

## 3. Frontend layer

**Technology:** React, Vite, JavaScript, CSS, Axios.

Responsibilities:

- Render the product discovery dashboard.
- Collect search query and filter inputs.
- Display ranked products and product details.
- Display personalized and item-to-item recommendations.
- Manage wishlist interactions.
- Send activity events to the backend.
- Display analytics returned by the API.
- Show API health and request loading/error states.

The frontend should not calculate authoritative ranking scores. Ranking and recommendation logic belongs in the backend.

## 4. API layer

**Technology:** FastAPI.

Responsibilities:

- Expose HTTP endpoints.
- Validate request parameters and payloads.
- Call the relevant service layer.
- Return JSON responses.
- Provide interactive API documentation through OpenAPI.

Known integration endpoints:

- `GET /api/health`
- `POST /api/search/`
- `GET /api/recommendations/product/{product_id}`
- `GET /api/recommendations/personalized/{visitor_id}`
- `GET /api/wishlist/{visitor_id}`
- `POST /api/wishlist/`
- `DELETE /api/wishlist/{visitor_id}/{product_id}`
- `POST /api/events/`
- `GET /api/analytics/overview`

Use `/docs` to inspect the exact live schemas.

## 5. Search and retrieval layer

### 5.1 Input

A search request contains a user query and may contain a requested result count and visitor identifier.

Example conceptual payload:

```json
{
  "query": "wireless headphones",
  "top_k": 10,
  "visitor_id": "visitor-example"
}
```

The actual API schema is defined by the backend request model.

### 5.2 Stage 1 — Candidate retrieval

The first stage aims for recall: find a broad set of plausible products.

Potential retrieval signals used in the project include:

| Signal | Role |
|---|---|
| TF-IDF | Lexical term relevance |
| BM25 | Probabilistic lexical ranking |
| Semantic similarity | Meaning-aware text retrieval |
| CLIP / image-text similarity | Multimodal signal when configured |

A query may be processed by more than one retriever. Each retriever returns candidate product IDs and a ranking or score.

### 5.3 Candidate fusion

The candidate lists can be combined using Reciprocal Rank Fusion (RRF). RRF combines ranks from multiple lists without requiring their raw scores to share the same scale.

A common form is:

\[
RRF(d) = \sum_{r \in R} \frac{1}{k + rank_r(d)}
\]

Where:

- \(d\) is a candidate product.
- \(R\) is the set of ranking lists.
- \(rank_r(d)\) is the rank of product \(d\) in list \(r\).
- \(k\) is a smoothing constant.

Only signals actually enabled in the runtime should be included in the fusion.

### 5.4 Stage 2 — Cross-Encoder reranking

The reranker receives the query and each candidate product representation. It scores query-product relevance jointly.

```mermaid
flowchart TD
    Q[Search query] --> T[TF-IDF retrieval]
    Q --> B[BM25 retrieval]
    Q --> S[Semantic retrieval]
    Q --> M[Multimodal retrieval]
    T --> F[Candidate fusion]
    B --> F
    S --> F
    M --> F
    F --> TOP[Top candidate pool]
    TOP --> CE[Cross-Encoder scoring]
    CE --> SORT[Sort by reranker score]
    SORT --> OUT[Top-K response]
```

The Cross-Encoder is more computationally expensive than first-stage retrieval, so it is applied to a limited candidate pool rather than the entire catalog.

## 6. Recommendation layer

The recommendation service exposes at least two user-facing flows.

### 6.1 Product-to-product recommendations

Input: a product identifier.

Conceptual flow:

1. Resolve the source product.
2. Find candidate products similar to it.
3. Rank or filter candidates.
4. Return the requested number of recommendations.

### 6.2 Personalized recommendations

Input: a visitor identifier.

Conceptual flow:

1. Read available visitor activity.
2. Derive preference signals from recorded events.
3. Retrieve products relevant to those signals.
4. Avoid unsuitable duplicates where possible.
5. Return recommendations and whether personalization was active.

### 6.3 Cold-start fallback

A visitor with little or no recorded activity may not have enough information for personalized ranking. In that case, the service can return a fallback list, such as generally relevant or popular products, depending on the implementation.

### 6.4 Not currently claimed

Collaborative filtering should not be described as implemented unless a collaborative model, data pipeline, and evaluation have been added and tested.

## 7. Data layer

### Product catalog

The current project uses a processed Amazon product CSV dataset. The project context records a 2,000-product processed dataset at:

`data/processed/amazon_products.csv`

Product fields observed in the application include:

- `product_id`
- `title`
- `brand`
- `category`
- `price_usd`
- `price_inr`
- `rating`
- `rating_count`
- `image_url`
- retrieval and ranking score fields

The exact schema should be checked against the current CSV and backend model.

### SQLite

The project database is located at:

`data/novafind.db`

It supports application persistence such as wishlist items and visitor activity, subject to the actual schema in the repository.

Do not delete or recreate this database during frontend or Git setup.

## 8. Event and personalization flow

```mermaid
sequenceDiagram
    participant U as User
    participant FE as React Frontend
    participant API as FastAPI
    participant DB as SQLite
    participant REC as Recommendation Service

    U->>FE: Search / view / wishlist action
    FE->>API: POST event
    API->>DB: Persist event
    U->>FE: Open recommendations
    FE->>API: GET personalized recommendations
    API->>REC: visitor_id
    REC->>DB: Read visitor activity
    REC->>API: Ranked recommendations
    API->>FE: JSON response
    FE->>U: Render recommendations
```

Events should be recorded only when the corresponding user action occurs. Failed event tracking should not break the primary search or wishlist interaction.

## 9. Analytics flow

The analytics endpoint aggregates stored events into summary metrics, such as:

- Total events.
- Search count.
- Product-view count.
- Recommendation clicks.
- Wishlist count.
- Top search queries.
- Category distribution.

The dashboard should label metrics accurately and should not imply that a visitor-scoped result is a global or lifetime statistic.

## 10. Reliability, security, and performance

### Reliability

- Add timeouts to frontend API requests.
- Return clear HTTP errors from the API.
- Keep health checks lightweight.
- Handle empty visitor histories and missing product IDs.
- Keep event logging failures from blocking the main user action.

### Security

- Keep secrets in environment variables.
- Exclude `.env` files from Git.
- Validate all API input.
- Add authentication and authorization before exposing private visitor data in a public deployment.
- Review CORS origins before production deployment.

### Performance

- Keep first-stage retrieval efficient.
- Rerank a bounded candidate pool.
- Cache expensive static embeddings/indexes where appropriate.
- Measure p50/p95 latency for search and recommendation endpoints.
- Track model loading time and memory use.

## 11. Deployment topology

A simple deployment can run the frontend and API as separate services:

```mermaid
flowchart LR
    B[Browser] --> HOST[Frontend Hosting]
    HOST --> API[FastAPI Service]
    API --> DB[(Persistent SQLite Volume)]
    API --> DS[Product Dataset / Index Volume]
```

For production, use persistent storage for the SQLite database and model/index artifacts. A container or server restart must not erase persistent data.

## 12. Architecture decisions

| Decision | Reason |
|---|---|
| Separate frontend and backend | Independent UI and API development |
| FastAPI | Typed request handling and OpenAPI docs |
| Hybrid retrieval | Combines lexical and semantic strengths |
| Two-stage ranking | Broad retrieval followed by precise reranking |
| SQLite for local persistence | Simple local development and prototyping |
| Visitor activity | Enables personalization and behavioral analytics |

## 13. Known limitations and roadmap

Potential engineering improvements:

1. Automated tests for every API route and service.
2. Fixed relevance judgments and repeatable retrieval evaluation.
3. Offline index/model build scripts.
4. Explicit feature flags for optional multimodal retrieval.
5. Recommendation explanations based on real ranking signals.
6. Database migrations and backup/restore procedures.
7. Authentication and account-level preference controls.
8. Collaborative filtering only after a validated implementation.
9. Monitoring for latency, model failures, and empty retrieval results.
