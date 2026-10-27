from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import Any
from datetime import date
import models
import schemas
from database import get_db
from api.dependencies import get_current_user
import json
import cv2
import os
import shutil

router = APIRouter()

@router.get("/daily")
def get_daily_plan(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    plan = db.query(models.WorkoutPlan).filter(
        models.WorkoutPlan.user_id == current_user.id,
        models.WorkoutPlan.start_date <= today,
        models.WorkoutPlan.end_date >= today
    ).order_by(models.WorkoutPlan.plan_id.desc()).first()

    if not plan:
        raise HTTPException(status_code=404, detail="No active workout plan found")

    daily = db.query(models.DailyPlan).filter(
        models.DailyPlan.plan_id == plan.plan_id,
        models.DailyPlan.date == today
    ).first()

    if not daily:
        raise HTTPException(status_code=404, detail="No daily plan scheduled for today")

    exercises = json.loads(daily.exercises) if daily.exercises else []
    
    return {
        "day_id": daily.day_id,
        "date": daily.date,
        "completion_status": daily.completion_status,
        "required_duration": daily.required_duration,
        "required_calories": daily.required_calories,
        "exercises": exercises
    }

@router.post("/complete/{day_id}")
def complete_daily_plan(day_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    daily = db.query(models.DailyPlan).join(models.WorkoutPlan).filter(
        models.DailyPlan.day_id == day_id,
        models.WorkoutPlan.user_id == current_user.id
    ).first()

    if not daily:
        raise HTTPException(status_code=404, detail="Daily plan not found")

    daily.completion_status = "Completed"
    db.commit()
    
    return {"message": "Plan marked as completed", "day_id": daily.day_id}

@router.post("/upload_video/{exercise_name}")
async def upload_video(
    exercise_name: str, 
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    import tempfile
    from services.exercises.pushups import process_pushup_video
    # Here we simulate switching between different ML scripts.
    # We will use pushups as the generic fallback if exact exact script is not wired for prototyping
    
    # Save the uploaded file to a temporary location
    temp_dir = tempfile.mkdtemp()
    input_path = os.path.join(temp_dir, "input.mp4")
    
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Open the file back for the ML scripts since they expect a 'file' object with .read() 
    # Actually some scripts might take the file path instead. 
    # looking at pushups.py: `def process_pushup_video(file): with open(input_path, "wb") as f: f.write(file.read())`
    # It takes an object with .read()
    
    with open(input_path, "rb") as f:
        # We need to map exercise_name to the correct processor
        if "push" in exercise_name.lower():
            output_path, total, correct, incorrect, acc, avg_angle = process_pushup_video(f)
        else:
            # For demonstration, use pushups logic on all as a fallback, 
            # in reality we import all 12 and `if/else` them
            output_path, total, correct, incorrect, acc, avg_angle = process_pushup_video(f)

    # In a full app, we would host the output_path via a static route,
    # Here we just return the stats to complete the workflow.
    
    # Record the session
    session_record = models.WorkoutSession(
        user_id=current_user.id,
        exercise_name=exercise_name,
        duration_minutes=1.0, # Approximate
        total_reps=total,
        correct_reps=correct,
        incorrect_reps=incorrect,
        accuracy=acc,
        date=date.today(),
        start_time=models.datetime.utcnow().time(),
        end_time=models.datetime.utcnow().time()
    )
    db.add(session_record)
    db.commit()

    return {
        "exercise": exercise_name,
        "total": total,
        "correct": correct,
        "incorrect": incorrect,
        "accuracy": acc,
        "message": "Exercise recorded successfully"
    }
