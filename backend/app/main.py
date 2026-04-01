import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.rate_limit import limiter
from app.api.routes import deals, profile, rates

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Engine for generating full DealLens 10-Yr Cash Flows."
)

# Apply CORS constraints
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Attach rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Global custom Exception handler — log full detail server-side, sanitize client response in prod
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    if settings.ENVIRONMENT == "production":
        content = {"detail": "An internal error occurred. Please try again."}
    else:
        content = {"detail": "Internal Server Error", "message": str(exc)}
    return JSONResponse(status_code=500, content=content)

# Register routes
app.include_router(deals.router)
app.include_router(profile.router)
app.include_router(rates.router)

@app.get("/health")
async def health_check():
    """Simple health probe for deployment environments."""
    return {"status": "ok", "version": "1.0.0"}
