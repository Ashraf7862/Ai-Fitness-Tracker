import json
from database import SessionLocal
from models import WorkoutSession, DailyPlan

def clean_database():
    db = SessionLocal()
    try:
        # 1. Delete WorkoutSessions for Pull-ups
        deleted_count = db.query(WorkoutSession).filter(WorkoutSession.exercise_name == "Pull-ups").delete()
        print(f"Deleted {deleted_count} WorkoutSession entries for Pull-ups.")

        # 2. Update DailyPlans to remove Pull-ups from the JSON exercises list
        plans = db.query(DailyPlan).all()
        updated_plans_count = 0
        for plan in plans:
            try:
                exercises = json.loads(plan.exercises)
                filtered = [ex for ex in exercises if ex.get("name") != "Pull-ups"]
                if len(filtered) != len(exercises):
                    plan.exercises = json.dumps(filtered)
                    updated_plans_count += 1
            except Exception as e:
                print(f"Error parsing JSON for plan {plan.id}: {e}")
        
        print(f"Updated {updated_plans_count} DailyPlan entries to remove Pull-ups.")
        
        db.commit()
        print("Database cleanup successful.")
    except Exception as e:
        db.rollback()
        print(f"Error during database cleanup: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    clean_database()
