# NovaFind — Hybrid Multimodal Search & Two-Stage Recommender

> An AI-powered product discovery platform combining hybrid retrieval, multimodal product understanding, two-stage ranking, and personalized recommendations.

**Project category:** AI / Machine Learning / Information Retrieval / Recommendation Systems  
**Backend:** Python, FastAPI  
**Frontend:** React, Vite  
**Database:** SQLite  
**Product name:** NovaFind

---

## 1. Overview

NovaFind helps users discover relevant products through a search and recommendation pipeline. Instead of relying on a single keyword-matching method, the platform combines multiple retrieval signals and then improves the candidate order with a second-stage ranking model.

The application also provides product-to-product recommendations, personalized recommendations based on recorded activity, a wishlist, event tracking, and an analytics dashboard.

### Main capabilities

- Hybrid product search using lexical and semantic retrieval signals.
- Multimodal retrieval capability for text and product-image signals, where image features are available.
- Two-stage recommendation:
  1. Candidate retrieval.
  2. Cross-Encoder reranking.
- Product-to-product recommendations.
- Personalized recommendations using visitor activity.
- Cold-start recommendation fallback.
- Wishlist management.
- Search and product interaction event tracking.
- Analytics overview and dashboard.
- React-based product discovery interface.

> **Implementation note:** Feature availability depends on the configured models, indexed dataset, and backend routes. Collaborative filtering is not currently represented as a completed feature; do not describe it as implemented unless it is added and tested.

---

## 2. System architecture

```mermaid
flowchart TB
    U[User] --> FE[React + Vite Frontend]
    FE --> API[FastAPI REST API]

    API --> SR[Hybrid Search Service]
    API --> RS[Recommendation Service]
    API --> WS[Wishlist Service / Routes]
    API --> ES[Event Tracking]
    API --> AN[Analytics Routes]

    SR --> LEX[Lexical Retrieval<br/>TF-IDF / BM25]
    SR --> SEM[Semantic Retrieval]
    SR --> MM[Image / Multimodal Signals]
    LEX --> FUSION[Candidate Fusion]
    SEM --> FUSION
    MM --> FUSION
    FUSION --> RERANK[Cross-Encoder Reranker]
    RERANK --> RESULTS[Ranked Product Results]

    RS --> HIST[Visitor Activity]
    RS --> ITEM[Item-to-Item Similarity]
    RS --> COLD[Cold-start Fallback]
    HIST --> RS

    WS --> DB[(SQLite)]
    ES --> DB
    AN --> DB
    SR --> IDX[Product Dataset / Search Index]
    RS --> IDX

    RESULTS --> API
    API --> FE
```

See [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) for the detailed architecture and data flows.

---

## 3. Search pipeline

NovaFind uses a two-stage retrieval and ranking design.

### Stage 1 — Candidate retrieval

The search layer gathers candidate products using available retrieval methods:

- **TF-IDF:** lexical similarity based on term importance.
- **BM25:** term-based ranking with document-length normalization.
- **Semantic retrieval:** embedding-based similarity for meaning-aware matching.
- **Multimodal signal:** image/text similarity when the relevant image embeddings and model are configured.

The candidate lists can be fused using a rank-fusion strategy such as Reciprocal Rank Fusion (RRF). The exact active signals depend on runtime configuration.

### Stage 2 — Reranking

A Cross-Encoder evaluates the query and each candidate together. Its score is used to improve the ordering of the retrieved candidates.

```mermaid
flowchart LR
    Q[User Query] --> RET[Stage 1: Candidate Retrieval]
    RET --> C[Top-K Candidate Products]
    C --> CE[Stage 2: Cross-Encoder Reranking]
    CE --> R[Final Ranked Results]
    R --> UI[Search Results UI]
```

---

## 4. Technology stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend API | FastAPI, Python |
| Data storage | SQLite |
| Product data | CSV dataset |
| Lexical retrieval | TF-IDF, BM25 |
| Semantic retrieval | Embedding-based search |
| Reranking | Cross-Encoder |
| Multimodal capability | Image/text feature retrieval, when configured |
| HTTP communication | Axios |
| API documentation | FastAPI OpenAPI / Swagger UI |

---

## 5. Repository layout

The layout below is a documentation-level guide. Keep the actual filenames in your local repository if they differ.

```text
Multimodal-Recommendation-Engine/
├── backend/
│   └── app/
│       ├── main.py
│       ├── routes/
│       ├── services/
│       └── ...
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── ...
│   ├── package.json
│   └── ...
├── data/
│   ├── processed/
│   │   └── amazon_products.csv
│   └── novafind.db
├── docs/
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── API_OVERVIEW.md
│   ├── PROJECT_STRUCTURE.md
│   └── DEVELOPMENT_SETUP.md
├── .gitignore
└── README.md
```

---

## 6. Local development setup

### Prerequisites

- Git
- Python version supported by the backend dependencies
- Node.js and npm
- A terminal such as PowerShell
- Product dataset and any required model/index artifacts

### Backend

From the repository root:

```powershell
cd E:\Multimodal-Recommendation-Engine
python -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Install dependencies using the backend dependency file that exists in your repository. For example, if the project has `backend\requirements.txt`:

```powershell
pip install -r backend\requirements.txt
```

Start the API:

```powershell
python -m uvicorn app.main:app --app-dir backend --reload
```

Expected local API address:

- API: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### Frontend

Open a second PowerShell terminal:

```powershell
cd E:\Multimodal-Recommendation-Engine\frontend
npm install
npm run dev
```

Vite prints the local frontend URL in the terminal.

### Frontend API URL

If the frontend uses `VITE_API_BASE_URL`, create `frontend/.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Do not commit real secrets or private API keys.

---

## 7. API overview

The following routes are known from the current project integration. Confirm request and response schemas in Swagger UI before writing external clients.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| POST | `/api/search/` | Search products |
| GET | `/api/recommendations/product/{product_id}` | Similar-product recommendations |
| GET | `/api/recommendations/personalized/{visitor_id}` | Personalized recommendations |
| GET | `/api/wishlist/{visitor_id}` | Read visitor wishlist |
| POST | `/api/wishlist/` | Add a product to wishlist |
| DELETE | `/api/wishlist/{visitor_id}/{product_id}` | Remove a wishlist item |
| POST | `/api/events/` | Record a user activity event |
| GET | `/api/analytics/overview` | Analytics summary |

---

## 8. Data and privacy

- Use synthetic or appropriately licensed product data for public demonstrations.
- Do not commit `.env` files, API keys, access tokens, or credentials.
- Review dataset and image licensing before publishing data or assets.
- Avoid storing personally identifying information in visitor activity.
- The visitor identifier should be treated as an application identifier, not as proof of a real-world identity.

---

## 9. Current scope and future improvements

### Current documented scope

- Hybrid search and candidate fusion.
- Cross-Encoder reranking.
- Product similarity and personalized recommendation endpoints.
- Cold-start fallback.
- Wishlist and event tracking.
- Analytics overview.
- React frontend integration.

### Potential next steps

- Add automated evaluation datasets and precision/recall/NDCG reporting.
- Add recommendation explanations with traceable signals.
- Add robust offline model/index build scripts.
- Add API and service unit tests.
- Add Docker-based local deployment.
- Add authentication and user-account support if required.
- Add collaborative filtering only after implementation and offline evaluation.
- Add model/version monitoring and latency measurements.

---

## 10. Evaluation

Recommended retrieval and recommendation metrics:

| Metric | What it measures |
|---|---|
| Recall@K | Fraction of relevant products retrieved in top K |
| Precision@K | Fraction of top K results that are relevant |
| MRR@K | Position of the first relevant result |
| NDCG@K | Ranking quality with graded relevance |
| Coverage | Portion of catalog exposed by recommendations |
| Diversity | Variety within recommendation lists |
| Latency | Search/recommendation response time |

Keep a fixed query set and relevance judgments so changes to retrieval or reranking can be compared fairly.

---

## 11. Git quick start

From the project root:

```powershell
git init
git status
git add .
git status
git commit -m "Initial commit: NovaFind hybrid multimodal recommender"
```

Before `git add .`, verify that `.env`, virtual environments, `node_modules`, caches, and private credentials are excluded. Decide deliberately whether the product dataset, SQLite database, and model artifacts should be versioned; large or licensed data files may belong in external storage or Git LFS.

---

## 12. License

Add a license only after deciding how you want others to use, modify, and distribute this project. Until then, do not imply that the repository is open-source under a particular license.
