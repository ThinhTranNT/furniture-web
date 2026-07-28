import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine, Base
from app.models.product import Product
from app.routers import products_router, categories_router, rooms_router
from app.seed import seed_database

# Register SQLite dialect fallbacks for in-memory / local dev
@compiles(ARRAY, "sqlite")
def compile_array_sqlite(element, compiler, **kw):
    return "JSON"

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(element, compiler, **kw):
    return "JSON"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} in environment '{settings.APP_ENV}'...")
    logger.info(f"Database URL: {settings.async_database_url}")

    # Check database connectivity and auto-create tables if running in SQLite / dev mode
    try:
        async with engine.begin() as conn:
            if engine.dialect.name == "sqlite":
                await conn.run_sync(Base.metadata.create_all)

        # Auto-seed database if empty
        await seed_database()
    except Exception as exc:
        logger.warning(f"Database initialization warning: {exc}")

    yield
    logger.info("Shutting down Application...")

app = FastAPI(
    title=settings.APP_NAME,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan
)

# CORS setup using configured origins list
origins = settings.cors_origins
logger.info(f"Configured CORS origins: {origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Exception Handler to ensure CORS headers are present even on 500 errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": f"Internal Server Error: {str(exc)}"
        }
    )

# Root health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}

# Include routers
app.include_router(products_router)
app.include_router(categories_router)
app.include_router(rooms_router)
