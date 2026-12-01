import json
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from api.dependencies import get_current_user
from database import get_db
from services.workout_generator import generate_workout_plan

router = APIRouter()


def _build_plan_summary(plan: models.WorkoutPlan, db: Session) -> dict[str, Any]:
    today = date.today()
    today_daily = (
        db.query(models.DailyPlan)
        .filter(
            models.DailyPlan.plan_id == plan.plan_id,
            models.DailyPlan.date == today,
        )
        .first()
    )
    today_exercises = json.loads(today_daily.exercises) if today_daily and today_daily.exercises else []
    return {
        "plan_id": plan.plan_id,
        "goal": plan.goal,
        "total_days": plan.total_days,
        "start_date": str(plan.start_date),
        "end_date": str(plan.end_date),
        "required_calories": today_daily.required_calories if today_daily else None,
        "today_exercises": today_exercises,
    }


@router.get("/", response_model=schemas.UserProfileResponse)
def get_profile(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    profile = (
        db.query(models.UserProfile)
        .filter(models.UserProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.post("/", response_model=schemas.UserProfileSaveResponse)
def create_or_update_profile(
    profile_in: schemas.UserProfileCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    profile = (
        db.query(models.UserProfile)
        .filter(models.UserProfile.user_id == current_user.id)
        .first()
    )
    update_data = profile_in.model_dump(exclude_unset=True)

    if profile:
        for field, value in update_data.items():
            setattr(profile, field, value)
    else:
        profile = models.UserProfile(
            user_id=current_user.id,
            **profile_in.model_dump(),
        )
        db.add(profile)

    try:
        db.commit()
        db.refresh(profile)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to save user profile.") from exc

    today = date.today()
    existing_active = (
        db.query(models.WorkoutPlan)
        .filter(
            models.WorkoutPlan.user_id == current_user.id,
            models.WorkoutPlan.start_date <= today,
            models.WorkoutPlan.end_date >= today,
        )
        .order_by(models.WorkoutPlan.plan_id.desc())
        .first()
    )

    plan_generated = False
    active_plan = existing_active
    if active_plan is None:
        try:
            active_plan = generate_workout_plan(current_user.id, db, force_regenerate=False)
            plan_generated = active_plan is not None
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail="Profile saved, but workout plan generation failed.",
            ) from exc

    if not active_plan:
        raise HTTPException(status_code=500, detail="Profile saved, but no active workout plan is available.")

    summary = _build_plan_summary(active_plan, db)
    response_data = schemas.UserProfileResponse.model_validate(profile).model_dump()
    response_data["has_active_plan"] = True
    response_data["plan_generated"] = plan_generated
    response_data["plan_summary"] = summary
    return response_data
