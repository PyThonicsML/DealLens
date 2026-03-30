from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.rate_limit import limiter
from app.api.routes import deals, profile, rates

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

# Global custom Exception handler explicitly enforcing JSON returns instead of raw traces
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error", "message": str(exc)},
    )

# Register routes
app.include_router(deals.router)
app.include_router(profile.router)
app.include_router(rates.router)

@app.get("/health")
async def health_check():
    """Simple health probe for deployment environments."""
    return {"status": "ok", "version": "1.0.0"}
