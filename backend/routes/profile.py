from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Any
import models
import schemas
from database import get_db
from api.dependencies import get_current_user
# from services.planner import generate_workout_plan # we will implement this next

router = APIRouter()

@router.get("/", response_model=schemas.UserProfileResponse)
def get_profile(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    profile = db.query(models.UserProfile).filter(models.UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@router.post("/", response_model=schemas.UserProfileResponse)
def create_or_update_profile(
    profile_in: schemas.UserProfileCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    profile = db.query(models.UserProfile).filter(models.UserProfile.user_id == current_user.id).first()
    if profile:
        for var, value in vars(profile_in).items():
            setattr(profile, var, value)
    else:
        profile = models.UserProfile(
            user_id=current_user.id,
            **profile_in.dict()
        )
        db.add(profile)
    
    db.commit()
    db.refresh(profile)
    
    # After saving profile, generate a workout plan
    from services.workout_generator import generate_workout_plan
    generate_workout_plan(current_user.id, db)
    
    return profile
