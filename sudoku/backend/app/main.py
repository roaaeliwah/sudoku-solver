"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.core.config import settings
from app.api.routes import solve, generate, validate

app = FastAPI(title=settings.APP_NAME)

# Solve traces can contain thousands of arc events; compress them for the client.
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Allow the Angular dev server to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(solve.router, prefix="/api", tags=["solve"])
app.include_router(generate.router, prefix="/api", tags=["generate"])
app.include_router(validate.router, prefix="/api", tags=["validate"])


@app.get("/")
def root():
    """Health check."""
    return {"status": "ok"}
