from typing import Any

from fastapi.responses import JSONResponse

from app.common.errors import AppError


def error_response(error: AppError) -> JSONResponse:
    """Shape an AppError into the ErrorResponse envelope."""
    body: dict[str, Any] = {
        "error": {
            "code": error.code,
            "message": error.message,
        }
    }
    if error.details:
        body["error"]["details"] = error.details
    return JSONResponse(status_code=error.status_code, content=body)
