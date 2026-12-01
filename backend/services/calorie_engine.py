def calculate_bmr(gender: str, weight: float, height: float, age: int) -> float:
    if gender and gender.lower() == "male":
        return 10 * weight + 6.25 * height - 5 * age + 5
    elif gender and gender.lower() == "female":
        return 10 * weight + 6.25 * height - 5 * age - 161
    return 10 * weight + 6.25 * height - 5 * age - 78


def calculate_daily_targets(bmr: float, goal: str) -> tuple[float, float]:
    tdee = bmr * 1.375
    goal_lower = (goal or "").lower()
    if goal_lower == "fat loss":
        return tdee - 500, 400.0
    if goal_lower == "muscle gain":
        return tdee + 300, 250.0
    return tdee, 300.0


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
        "Standing Side Bends": 4.0,
        "Crunches": 5.0,
    }
    met = METS.get(exercise_name, 5.0)
    weight_val = weight if weight and weight > 0 else 70.0
    duration_val = max(0.0, duration_minutes or 0.0)
    return met * weight_val * (duration_val / 60.0)
