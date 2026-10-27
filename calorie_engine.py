def calculate_bmr(gender: str, weight: float, height: float, age: int) -> float:
    """
    Calculate Basal Metabolic Rate using the Mifflin-St Jeor Equation.
    weight in kg, height in cm, age in years
    """
    if gender.lower() == "male":
        return 10 * weight + 6.25 * height - 5 * age + 5
    elif gender.lower() == "female":
        return 10 * weight + 6.25 * height - 5 * age - 161
    else:
        # Average for 'Other'
        return 10 * weight + 6.25 * height - 5 * age - 78

def calculate_daily_targets(bmr: float, goal: str):
    """
    Calculate TDEE and workout burn goal based on generic multiplier and fitness goal.
    Returns (target_intake_calories, recommended_burn_goal)
    """
    # Assuming light-to-moderate activity multiplier
    tdee = bmr * 1.375
    
    if goal.lower() == "fat loss":
        target_intake = tdee - 500
        burn_goal = 400
    elif goal.lower() == "muscle gain":
        target_intake = tdee + 300
        burn_goal = 250
    else:
        target_intake = tdee
        burn_goal = 300
        
    return target_intake, burn_goal

def calculate_session_calories(exercise_name: str, duration_minutes: float, weight: float) -> float:
    """
    Calculate calories burned during a specific exercise session using MET values.
    """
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
    # Calories burned = MET * weight (kg) * time (hours)
    calories_burned = met * weight * (duration_minutes / 60.0)
    return calories_burned
