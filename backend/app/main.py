import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, Depends, status
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine, Base, get_db
from app.routers import products_router, products_excel_router, categories_router, rooms_router, contact_clicks_router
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
    # Hide password credentials when logging database URL
    logger.info(f"Database dialect: {engine.dialect.name}, host: {settings.DATABASE_HOST}:{settings.DATABASE_PORT}")

    # Check database connectivity on startup
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
            if engine.dialect.name == "sqlite":
                await conn.run_sync(Base.metadata.create_all)
                # Auto-seed database ONLY when running SQLite / local dev
                await seed_database()
    except Exception as exc:
        logger.error(f"Critical error connecting to database during startup: {exc}", exc_info=True)
        if settings.APP_ENV == "production":
            raise RuntimeError(f"Database connection failure on startup: {exc}") from exc

    yield
    logger.info("Shutting down Application...")

app = FastAPI(
    title=settings.APP_NAME,
    openapi_url="/openapi.json" if settings.APP_DEBUG else None,
    docs_url="/docs" if settings.APP_DEBUG else None,
    redoc_url="/redoc" if settings.APP_DEBUG else None,
    lifespan=lifespan
)

media_dir = Path(settings.PRODUCT_MEDIA_DIR).resolve() if settings.PRODUCT_MEDIA_DIR else Path(__file__).resolve().parents[2] / "media" / "cleaned"
app.mount("/media/products", StaticFiles(directory=media_dir, check_dir=False), name="product-media")

# CORS setup using configured origins list
origins = settings.cors_origins
logger.info(f"Configured CORS origins: {origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept", "Content-Type"],
)

# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.url.path}: {exc}", exc_info=True)

    # Hide detailed exception message in production to prevent information disclosure
    detail_msg = str(exc) if settings.APP_DEBUG else "Internal Server Error"

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": detail_msg}
    )

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}


@app.get("/ready", tags=["Health"])
async def readiness_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}
    except Exception as exc:
        logger.error(f"Healthcheck database ping failed: {exc}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "database": "disconnected"}
        )

# Include routers
app.include_router(products_router)
app.include_router(products_excel_router)
app.include_router(categories_router)
app.include_router(rooms_router)
app.include_router(contact_clicks_router)
