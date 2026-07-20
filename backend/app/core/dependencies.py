from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.auth.repository import UserRepository
from app.common.errors import UnauthorizedError
from app.core.security import decode_access_token
from app.db.database import get_db
from app.models.user import User

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedError()

    try:
        payload = decode_access_token(credentials.credentials)
    except JWTError:
        raise UnauthorizedError()

    user_id: str | None = payload.get("sub")
    if not user_id:
        raise UnauthorizedError()

    repo = UserRepository(db)
    user = repo.get_by_id(user_id)
    if user is None:
        raise UnauthorizedError()

    return user
