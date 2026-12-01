import json
from datetime import date, timedelta
from typing import Optional

from sqlalchemy.orm import Session

import models
from services.calorie_engine import calculate_bmr, calculate_daily_targets


def _deduplicate_exercises(exercises: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for ex in exercises:
        name = ex.get("name")
        if name and name not in seen:
            seen.add(name)
            unique.append(dict(ex))
    return unique


def generate_workout_plan(
    user_id: int,
    db: Session,
    force_regenerate: bool = False,
) -> Optional[models.WorkoutPlan]:
    """Generate (or regenerate) a personalized WorkoutPlan and DailyPlan schedule."""
    profile = (
        db.query(models.UserProfile)
        .filter(models.UserProfile.user_id == user_id)
        .first()
    )
    if not profile:
        raise ValueError("User profile not found.")

    if not profile.age or not profile.weight or not profile.height:
        raise ValueError("Age, weight, and height are required to generate a workout plan.")

    today = date.today()

    existing_active = (
        db.query(models.WorkoutPlan)
        .filter(
            models.WorkoutPlan.user_id == user_id,
            models.WorkoutPlan.end_date >= today,
        )
        .order_by(models.WorkoutPlan.plan_id.desc())
        .all()
    )

    if existing_active and not force_regenerate:
        return existing_active[0]

    if existing_active and force_regenerate:
        for old_plan in existing_active:
            db.query(models.DailyPlan).filter(
                models.DailyPlan.plan_id == old_plan.plan_id,
                models.DailyPlan.date >= today,
            ).delete(synchronize_session=False)

            if old_plan.start_date >= today:
                db.delete(old_plan)
            else:
                old_plan.end_date = today - timedelta(days=1)
        db.flush()

    bmr = calculate_bmr(profile.gender, profile.weight, profile.height, profile.age)
    _, burn_goal = calculate_daily_targets(bmr, profile.fitness_goal)

    total_days = max(1, (profile.plan_duration or 1) * 30)
    start_date = today
    end_date = start_date + timedelta(days=total_days - 1)

    plan = models.WorkoutPlan(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        goal=profile.fitness_goal,
        total_days=total_days,
    )
    db.add(plan)
    db.flush()

    level = profile.fitness_level or "Beginner"
    base_reps = 10 if level == "Beginner" else (15 if level == "Intermediate" else 20)
    base_duration = 30

    warmup = [
        {"name": "Jumping Jacks", "type": "reps", "target": base_reps * 2},
        {"name": "Standing March", "type": "reps", "target": base_reps * 2},
        {"name": "Arm Circles", "type": "reps", "target": base_reps * 2},
    ]
    core = [
        {"name": "Cobra Stretch", "type": "time", "target": base_duration},
        {"name": "Side Plank", "type": "time", "target": base_duration},
        {"name": "Plank", "type": "time", "target": base_duration},
        {"name": "Mountain Climbers", "type": "reps", "target": base_reps * 2},
        {"name": "Standing Side Bends", "type": "reps", "target": base_reps * 2},
    ]
    strength = [
        {"name": "Squats", "type": "reps", "target": base_reps},
        {"name": "Push-ups", "type": "reps", "target": base_reps},
        {"name": "Lunges", "type": "reps", "target": base_reps},
    ]
    flexibility = [
        {"name": "Cobra Stretch", "type": "time", "target": base_duration + 15},
        {"name": "Standing Side Bends", "type": "reps", "target": base_reps * 2},
    ]

    goal_lower = str(profile.fitness_goal or "").lower()

    for i in range(total_days):
        day_date = start_date + timedelta(days=i)
        day_exercises = list(warmup)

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

        day_exercises = _deduplicate_exercises(day_exercises)

        daily = models.DailyPlan(
            plan_id=plan.plan_id,
            date=day_date,
            exercises=json.dumps(day_exercises),
            required_duration=15.0,
            required_calories=burn_goal,
            completion_status="Pending",
        )
        db.add(daily)

    db.commit()
    db.refresh(plan)
    return plan
