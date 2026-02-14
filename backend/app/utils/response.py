"""Unified API response format."""
from typing import Any, Optional


def api_success(data: Any = None, message: str = "Success") -> dict:
    """Return success response."""
    return {"code": 0, "message": message, "data": data}


def api_error(message: str = "Error", code: int = 1) -> dict:
    """Return error response."""
    return {"code": code, "message": message}
