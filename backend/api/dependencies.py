from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

import models
from core.config import settings
from database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")


def get_user_from_token(token: str, db: Session) -> Optional[models.User]:
    """Decode a JWT access token and return the corresponding User or None."""
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        raw_user_id = payload.get("sub")
        if raw_user_id is None:
            return None
        user_id = int(raw_user_id)
    except (JWTError, ValueError, TypeError):
        return None
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_current_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> models.User:
    user = get_user_from_token(token, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
