import json
from database import SessionLocal
from models import WorkoutSession, DailyPlan

def adapt_workout_difficulty(user_id: int, current_date):
    """
    Checks recent performance (last 5 days) and adjusts the upcoming DailyPlans.
    """
    db = SessionLocal()
    try:
        # Get last 5 sessions
        recent_sessions = db.query(WorkoutSession).filter(
            WorkoutSession.user_id == user_id,
            WorkoutSession.date <= current_date
        ).order_by(WorkoutSession.date.desc()).limit(5).all()

        if len(recent_sessions) < 5:
            return

        avg_accuracy = sum(s.accuracy for s in recent_sessions) / 5.0
        
        multiplier = 1.0
        if avg_accuracy > 85.0:
            multiplier = 1.10
        elif avg_accuracy < 60.0:
            multiplier = 0.90
        
        if multiplier != 1.0:
            # Adjust future daily plans
            future_plans = db.query(DailyPlan).filter(
                DailyPlan.plan.has(user_id=user_id),
                DailyPlan.date > current_date
            ).all()

            for daily in future_plans:
                exercises = json.loads(daily.exercises)
                for ex in exercises:
                    if ex["type"] == "reps":
                        ex["target"] = int(max(1, ex["target"] * multiplier))
                    elif ex["type"] == "time":
                        ex["target"] = int(max(10, ex["target"] * multiplier))
                daily.exercises = json.dumps(exercises)
                
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error adapting workout: {e}")
    finally:
        db.close()
