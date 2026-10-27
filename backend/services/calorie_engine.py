def calculate_bmr(gender: str, weight: float, height: float, age: int) -> float:
    if gender and gender.lower() == "male":
        return 10 * weight + 6.25 * height - 5 * age + 5
    elif gender and gender.lower() == "female":
        return 10 * weight + 6.25 * height - 5 * age - 161
    else:
        return 10 * weight + 6.25 * height - 5 * age - 78

def calculate_daily_targets(bmr: float, goal: str):
    tdee = bmr * 1.375
    if goal and goal.lower() == "fat loss":
        target_intake = tdee - 500
        burn_goal = 400
    else:
        # Default for General Fitness or Flexibility
        target_intake = tdee
        burn_goal = 300
    return target_intake, burn_goal

def calculate_session_calories(exercise_name: str, duration_minutes: float, weight: float) -> float:
    METS = {
        "Jumping Jacks": 8.0,
        "Cobra Stretch": 2.5,
        "Side Plank": 4.0,
        "Plank": 4.0,
        "Squats": 5.0,
        "Mountain Climbers": 8.0,
        "Push-ups": 6.0,
        "Standing March": 5.0,
        "Lunges": 6.0,
        "Arm Circles": 3.0,
        "Standing Side Bends": 4.0
    }
    met = METS.get(exercise_name, 5.0)
    weight_val = weight if weight else 70.0 # fallback
    return met * weight_val * (duration_minutes / 60.0)
