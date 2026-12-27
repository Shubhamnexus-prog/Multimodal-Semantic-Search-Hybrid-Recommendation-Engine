
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import (
    APP_NAME,
    APP_VERSION,
    FRONTEND_ORIGINS
)

from app.database import init_db

from app.middleware.request_logger import RequestLoggingMiddleware
from app.utils.logger import logger

from app.routes.search import router as search_router
from app.routes.wishlist import router as wishlist_router
from app.routes.recommendations import router as recommendations_router
from app.routes.analytics import router as analytics_router
from app.routes.events import router as events_router


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s...", APP_NAME)

    try:
        init_db()
        logger.info("Database initialized successfully.")

    except Exception:
        logger.exception("Database initialization failed.")
        raise

    yield

    logger.info("Shutting down %s...", APP_NAME)


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title=APP_NAME,
    description=(
        "NovaFind is an AI-powered product discovery platform "
        "featuring semantic search, hybrid retrieval, "
        "personalized recommendations, persistent wishlist "
        "and real-time analytics."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# ==========================================
# MIDDLEWARE
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"]
)

app.add_middleware(RequestLoggingMiddleware)


# ==========================================
# GLOBAL EXCEPTION HANDLER
# ==========================================

@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception
):
    request_id = getattr(
        request.state,
        "request_id",
        "unknown"
    )

    logger.exception(
        "Unhandled exception | request_id=%s | method=%s | path=%s",
        request_id,
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "request_id": request_id
        }
    )


# ==========================================
# ROOT ENDPOINT
# ==========================================

@app.get("/", tags=["System"])
def home():
    return {
        "success": True,
        "message": "Welcome to NovaFind",
        "application": APP_NAME,
        "version": APP_VERSION,
        "docs": "/docs"
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/api/health", tags=["System"])
def health():
    return {
        "success": True,
        "status": "healthy",
        "application": APP_NAME,
        "version": APP_VERSION
    }


# ==========================================
# API ROUTERS
# ==========================================

app.include_router(search_router)
app.include_router(wishlist_router)
app.include_router(recommendations_router)
app.include_router(analytics_router)
app.include_router(events_router)


# ==========================================
# REGISTERED ROUTES
# ==========================================

logger.info("%s application routes registered.", APP_NAME)
