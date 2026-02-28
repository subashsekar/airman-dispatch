"""Main FastAPI application for AIRMAN Dispatch Agent."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import get_settings
from src.database import init_db
from src.api import router
from src.routes import disruption, roster_version, metrics
from src.middleware.idempotency import IdempotencyMiddleware

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    print(f"Starting {settings.api_title} v{settings.api_version}")
    await init_db()
    print("Database initialized")
    yield
    # Shutdown
    print("Shutting down...")


app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="AI-powered flight school dispatch and roster management system - Level 2: Dynamic Reallocation",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Level 2 middleware
app.add_middleware(IdempotencyMiddleware)

# Include API routes
app.include_router(router, prefix="/api/v1")

# Level 2 routes
app.include_router(disruption.router)
app.include_router(roster_version.router)
app.include_router(metrics.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.api_title,
        "version": settings.api_version,
        "docs": "/docs",
        "health": "/api/v1/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
