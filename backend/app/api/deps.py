from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token, hash_api_key
from app.models import ApiKey, User

bearer = HTTPBearer(auto_error=False)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

UNAUTHORIZED = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing credentials")


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)
) -> User:
    """Dashboard auth: JWT bearer token."""
    if not creds:
        raise UNAUTHORIZED
    user_id = decode_access_token(creds.credentials)
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise UNAUTHORIZED
    return user


def get_ingest_user(
    api_key: str | None = Depends(api_key_header),
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """Event ingestion auth: X-API-Key (machines) or JWT (dashboard 'send test event')."""
    if api_key:
        row = db.scalar(select(ApiKey).where(ApiKey.key_hash == hash_api_key(api_key), ApiKey.revoked.is_(False)))
        if not row:
            raise UNAUTHORIZED
        return db.get(User, row.user_id)
    return get_current_user(creds, db)
