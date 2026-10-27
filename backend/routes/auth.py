from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi.security import OAuth2PasswordRequestForm
from typing import Any
import models
import schemas
from database import get_db
from core.security import verify_password, get_password_hash, create_access_token
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/register", response_model=schemas.UserResponse)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)) -> Any:
    logger.info(f"Attempting registration for {user_in.email}")
    try:
        user = db.query(models.User).filter(models.User.email == user_in.email).first()
        if user:
            logger.warning(f"Registration failed: User {user_in.email} already exists")
            raise HTTPException(
                status_code=400,
                detail="The user with this email already exists in the system.",
            )
        
        user = models.User(
            name=user_in.name,
            email=user_in.email,
            password_hash=get_password_hash(user_in.password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info(f"Successfully registered {user_in.email}")
        return user
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Database Integrity Error during registration: {str(e)}")
        raise HTTPException(status_code=400, detail="Database integrity error. Email may already be in use.")
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Unexpected error during registration: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to register user due to a server error")

@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Any:
    logger.info(f"Attempting login for {form_data.username}")
    try:
        user = db.query(models.User).filter(models.User.email == form_data.username).first()
        if not user or not verify_password(form_data.password, user.password_hash):
            logger.warning("Login failed: Incorrect email or password")
            raise HTTPException(status_code=400, detail="Incorrect email or password")
        
        logger.info(f"Successfully logged in {form_data.username}")
        return {
            "access_token": create_access_token(data={"sub": str(user.id)}),
            "token_type": "bearer",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during login: {str(e)}")
        raise HTTPException(status_code=500, detail="An error occurred during login")
