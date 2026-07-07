import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.services.db import connect_db, disconnect_db
from app.routes import scrape, history

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("scraper_ai")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Connect database
    logger.info("Initializing application startup...")
    await connect_db()
    yield
    # Shutdown: Disconnect database
    logger.info("Initializing application shutdown...")
    await disconnect_db()

app = FastAPI(
    title=settings.APP_NAME,
    description="Backend API pour l'extraction de données web et l'audit par intelligence artificielle Gemini.",
    version="1.0.0",
    lifespan=lifespan,
    debug=settings.DEBUG
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(scrape.router)
app.include_router(history.router)

@app.get("/", tags=["General"])
async def root():
    """Root route indicating backend health and status."""
    return {
        "status": "online",
        "app_name": settings.APP_NAME,
        "docs_url": "/docs",
        "version": "1.0.0"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global handler to catch and format unhandled exceptions."""
    logger.error(f"Unhandled exception occurred at {request.url.path}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": f"Une erreur interne est survenue: {str(exc)}"}
    )
