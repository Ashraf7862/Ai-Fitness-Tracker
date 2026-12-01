import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import models
import schemas
from api.dependencies import get_current_user
from core.security import create_access_token, get_password_hash, verify_password
from database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/register", response_model=schemas.UserResponse)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)) -> Any:
    email = user_in.email.strip().lower()
    logger.info("Attempting registration for %s", email)
    try:
        existing = (
            db.query(models.User)
            .filter(func.lower(models.User.email) == email)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail="An account with this email already exists.",
            )

        user = models.User(
            name=user_in.name,
            email=email,
            password_hash=get_password_hash(user_in.password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        logger.error("Unexpected error during registration: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to register user due to a server error.")


@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Any:
    username = form_data.username.strip()
    try:
        user = (
            db.query(models.User)
            .filter(models.User.email == username)
            .first()
        )
        if not user:
            user = (
                db.query(models.User)
                .filter(func.lower(models.User.email) == username.lower())
                .first()
            )
        if not user or not verify_password(form_data.password, user.password_hash):
            raise HTTPException(status_code=400, detail="Incorrect email or password")

        return {
            "access_token": create_access_token(data={"sub": str(user.id)}),
            "token_type": "bearer",
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error during login: %s", exc)
        raise HTTPException(status_code=500, detail="An error occurred during login")


@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(get_current_user)) -> Any:
    return current_user
