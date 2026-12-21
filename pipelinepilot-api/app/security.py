import hmac

from fastapi import Header, HTTPException

from app.config import settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if not settings.api_key:
        raise HTTPException(status_code=503, detail="api key not configured")
    if not x_api_key or not hmac.compare_digest(
        x_api_key.encode(), settings.api_key.encode()
    ):
        raise HTTPException(status_code=401, detail="invalid or missing API key")
