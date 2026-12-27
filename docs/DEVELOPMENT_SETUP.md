# NovaFind Development Setup

## Requirements

- Windows 10/11
- Git
- Python compatible with the backend dependencies
- Node.js and npm
- VS Code (recommended)

## 1. Open the project

```powershell
cd E:\Multimodal-Recommendation-Engine
```

## 2. Backend environment

Create a virtual environment if the project does not already have one:

```powershell
python -m venv backend\.venv
```

Activate it:

```powershell
backend\.venv\Scripts\Activate.ps1
```

Install dependencies using the dependency file that exists in your backend. If `backend\requirements.txt` exists:

```powershell
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

Run the API from the repository root:

```powershell
python -m uvicorn app.main:app --app-dir backend --reload
```

Open:

- `http://127.0.0.1:8000/health` only if that route exists.
- `http://127.0.0.1:8000/api/health`
- `http://127.0.0.1:8000/docs`

## 3. Frontend

Open another terminal:

```powershell
cd E:\Multimodal-Recommendation-Engine\frontend
npm install
npm run dev
```

Use the URL printed by Vite.

## 4. Environment variables

If the frontend API client reads `VITE_API_BASE_URL`, set it in `frontend/.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Keep secrets in local environment files. Never commit real API keys or tokens.

## 5. Verify core features

1. Open the frontend.
2. Confirm the backend health indicator.
3. Search for a product query.
4. Open a product detail view.
5. Request similar-product recommendations.
6. Load personalized recommendations.
7. Add and remove a wishlist item.
8. Confirm events are recorded.
9. Open the analytics dashboard.

## 6. Troubleshooting

### Backend does not start

- Confirm the terminal is in the repository root.
- Confirm the backend virtual environment is activated.
- Confirm dependencies are installed.
- Confirm the `app.main` import path matches the repository.

### Frontend cannot reach the backend

- Confirm FastAPI is running.
- Confirm `VITE_API_BASE_URL` points to the API host.
- Check CORS settings in FastAPI.
- Inspect the browser developer console and Network tab.

### Dataset or model artifacts are missing

- Confirm the expected data files exist.
- Follow the project's data/index build scripts.
- Do not delete the SQLite database or generated artifacts without a backup.

### Git accidentally stages local files

Check `.gitignore` and run:

```powershell
git status
```

If a file was staged but not committed, unstage it with:

```powershell
git restore --staged path\to\file
```
