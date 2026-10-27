from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import date, timedelta
import models
from database import get_db
from api.dependencies import get_current_user

router = APIRouter()

@router.get("/")
def get_dashboard_data(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Calculate streak
    plans = db.query(models.DailyPlan).join(models.WorkoutPlan).filter(
        models.WorkoutPlan.user_id == current_user.id,
        models.DailyPlan.date <= date.today()
    ).order_by(models.DailyPlan.date.desc()).all()

    streak = 0
    for p in plans:
        if p.completion_status == "Completed":
            streak += 1
        else:
            if p.date < date.today():
                break # Streak broken

    # Calculate calories burned
    workouts = db.query(models.WorkoutSession).filter(
        models.WorkoutSession.user_id == current_user.id,
        models.WorkoutSession.date == date.today()
    ).all()
    
    from services.calorie_engine import calculate_session_calories
    profile = db.query(models.UserProfile).filter(models.UserProfile.user_id == current_user.id).first()
    weight = profile.weight if profile else 70.0
    
    total_calories = sum(
        calculate_session_calories(w.exercise_name, w.duration_minutes, weight) for w in workouts
    )

    return {
        "streak": streak,
        "calories_burned": round(total_calories, 2),
        "total_workouts": len(workouts),
        "total_sessions": len(workouts)
    }
