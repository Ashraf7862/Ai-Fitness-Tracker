import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import UserProfile, WorkoutPlan, DailyPlan
from services.calorie_engine import calculate_bmr, calculate_daily_targets

def generate_workout_plan(user_id: int, db: Session):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        return False

    # Prevent regenerating if an active one exists
    existing_plan = db.query(WorkoutPlan).filter(WorkoutPlan.user_id == user_id, WorkoutPlan.end_date >= datetime.now().date()).first()
    if existing_plan:
        return True # Or handle regenerate if needed

    bmr = calculate_bmr(profile.gender, profile.weight, profile.height, profile.age)
    target_intake, burn_goal = calculate_daily_targets(bmr, profile.fitness_goal)

    total_days = (profile.plan_duration or 1) * 30
    start_date = datetime.now().date()
    end_date = start_date + timedelta(days=total_days)

    plan = WorkoutPlan(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        goal=profile.fitness_goal,
        total_days=total_days
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    base_reps = 10 if profile.fitness_level == "Beginner" else (15 if profile.fitness_level == "Intermediate" else 20)
    base_duration = 30

    warmup = [
        {"name": "Jumping Jacks", "type": "reps", "target": base_reps * 2},
        {"name": "Standing March", "type": "reps", "target": base_reps * 2},
        {"name": "Arm Circles", "type": "reps", "target": base_reps * 2}
    ]
    core = [
        {"name": "Cobra Stretch", "type": "time", "target": base_duration},
        {"name": "Side Plank", "type": "time", "target": base_duration},
        {"name": "Plank", "type": "time", "target": base_duration},
        {"name": "Mountain Climbers", "type": "reps", "target": base_reps * 2},
        {"name": "Standing Side Bends", "type": "reps", "target": base_reps * 2}
    ]
    strength = [
        {"name": "Squats", "type": "reps", "target": base_reps},
        {"name": "Push-ups", "type": "reps", "target": base_reps},
        {"name": "Lunges", "type": "reps", "target": base_reps}
    ]
    flexibility = [
        {"name": "Cobra Stretch", "type": "time", "target": base_duration + 15},
        {"name": "Arm Circles", "type": "time", "target": base_duration},
        {"name": "Standing Side Bends", "type": "reps", "target": base_reps * 2}
    ]

    for i in range(total_days):
        day_date = start_date + timedelta(days=i)
        day_exercises = warmup.copy()
        
        goal_lower = str(profile.fitness_goal).lower()
        if "flexibility" in goal_lower:
            day_exercises.extend(flexibility)
            day_exercises.extend(core[:2])
        else:
            if i % 3 == 0:
                day_exercises.extend(strength)
            elif i % 3 == 1:
                day_exercises.extend(core)
            else:
                day_exercises.extend(strength)
                day_exercises.extend(core[:2])
        
        daily = DailyPlan(
            plan_id=plan.plan_id,
            date=day_date,
            exercises=json.dumps(day_exercises),
            required_duration=15.0,
            required_calories=burn_goal,
            completion_status="Pending"
        )
        db.add(daily)
    
    db.commit()
    return True
