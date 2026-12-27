# NovaFind Project Structure

This is a suggested logical layout based on the project integration. Preserve existing filenames and modules if the local repository uses a different arrangement.

```text
Multimodal-Recommendation-Engine/
│
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI application entry point
│   │   ├── routes/                 # HTTP route handlers
│   │   ├── services/               # Search and recommendation logic
│   │   └── ...                     # Models, config, database utilities
│   └── requirements.txt            # If present in this project
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── analytics/          # Analytics dashboard components
│   │   ├── services/
│   │   │   └── api.js              # Axios API client
│   │   ├── utils/
│   │   │   └── visitor.js          # Visitor ID helper
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   ├── package.json
│   └── ...
│
├── data/
│   ├── processed/
│   │   └── amazon_products.csv
│   └── novafind.db
│
├── docs/
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── API_OVERVIEW.md
│   ├── PROJECT_STRUCTURE.md
│   └── DEVELOPMENT_SETUP.md
│
├── .gitignore
└── README.md
```

## Backend responsibilities

- `main.py`: creates the FastAPI app, configures middleware, and registers routers.
- `routes/`: validates HTTP inputs and returns responses.
- `services/`: implements retrieval, ranking, recommendation, and supporting business logic.
- Database/model/config modules: own persistence, schemas, and runtime settings.

## Frontend responsibilities

- `App.jsx`: application shell, navigation, search/recommendation state, and page composition.
- `components/`: reusable UI components and dashboards.
- `services/api.js`: central HTTP client and API functions.
- `utils/visitor.js`: visitor identifier utility.
- CSS files: visual styling.

## Data responsibilities

- `amazon_products.csv`: processed product catalog.
- `novafind.db`: local persistent application database.
- Model/index files: generated retrieval artifacts; document their build process and storage location if they are required at runtime.

## Important

Before committing, inspect the real tree using:

```powershell
tree /F
```

Do not rename or move existing files merely to match this illustrative structure.
