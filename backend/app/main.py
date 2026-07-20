from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.router import router as auth_router
from app.common.errors import AppError
from app.config.settings import get_settings

_settings = get_settings()

app = FastAPI(
    title="auth-starter",
    version="1.0.0",
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc",
    openapi_url="/api/v1/openapi.json",
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[_settings.cors_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Global exception handler -> ErrorResponse envelope
# ---------------------------------------------------------------------------


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    body: dict = {
        "error": {
            "code": exc.code,
            "message": exc.message,
        }
    }
    if exc.details:
        body["error"]["details"] = exc.details
    return JSONResponse(status_code=exc.status_code, content=body)


# ---------------------------------------------------------------------------
# Startup: ensure all models are imported so SQLAlchemy metadata is complete
# ---------------------------------------------------------------------------


@app.on_event("startup")
async def startup() -> None:
    # Import models so that Base.metadata includes all tables.
    # In production the tables are created by migration scripts;
    # this import is solely to keep the ORM registry consistent.
    import app.models  # noqa: F401


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

API_PREFIX = "/api/v1"

app.include_router(auth_router, prefix=API_PREFIX)
