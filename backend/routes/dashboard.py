from datetime import date, datetime, timedelta
from typing import Any, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

import models
from api.dependencies import get_current_user
from database import get_db
from routes.workout import _enrich_daily_exercises, _get_active_daily_plan
from services.calorie_engine import calculate_session_calories
from services.exercises import get_exercise_metric_type

router = APIRouter()


def _to_date(value: Any) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def _calculate_workout_streak(
    user_id: int,
    sessions: list[models.WorkoutSession],
    db: Session,
    today: date,
) -> int:
    qualifying_dates: set[date] = set()

    for s in sessions:
        if (s.total_reps or 0) > 0 or (s.duration_minutes or 0) > 0:
            sess_date = _to_date(s.date)
            if sess_date is not None and sess_date <= today:
                qualifying_dates.add(sess_date)

    completed_plans = (
        db.query(models.DailyPlan.date)
        .join(models.WorkoutPlan)
        .filter(
            models.WorkoutPlan.user_id == user_id,
            models.DailyPlan.date <= today,
            models.DailyPlan.completion_status == "Completed",
        )
        .all()
    )
    for (plan_date,) in completed_plans:
        parsed_date = _to_date(plan_date)
        if parsed_date is not None and parsed_date <= today:
            qualifying_dates.add(parsed_date)

    if not qualifying_dates:
        return 0

    check_date = today if today in qualifying_dates else today - timedelta(days=1)
    streak = 0
    while check_date in qualifying_dates:
        streak += 1
        check_date -= timedelta(days=1)

    return streak


@router.get("/")
def get_dashboard_data(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    today = date.today()

    all_sessions = (
        db.query(models.WorkoutSession)
        .filter(models.WorkoutSession.user_id == current_user.id)
        .order_by(models.WorkoutSession.date.desc(), models.WorkoutSession.session_id.desc())
        .all()
    )
    streak = _calculate_workout_streak(current_user.id, all_sessions, db, today)

    profile = (
        db.query(models.UserProfile)
        .filter(models.UserProfile.user_id == current_user.id)
        .first()
    )
    weight = profile.weight if profile and profile.weight else 70.0

    today_sessions = [s for s in all_sessions if s.date == today]
    today_calories = sum(
        calculate_session_calories(s.exercise_name, s.duration_minutes, weight)
        for s in today_sessions
    )
    total_calories = sum(
        calculate_session_calories(s.exercise_name, s.duration_minutes, weight)
        for s in all_sessions
    )
    total_duration = sum(float(s.duration_minutes or 0.0) for s in all_sessions)
    avg_accuracy = (
        sum(float(s.accuracy or 0.0) for s in all_sessions) / len(all_sessions)
        if all_sessions
        else 0.0
    )

    _, daily = _get_active_daily_plan(current_user.id, db, today)
    today_plan_summary = None
    if daily:
        _, completed_exercises, total_exercises = _enrich_daily_exercises(
            daily, current_user.id, db
        )
        today_plan_summary = {
            "day_id": daily.day_id,
            "status": daily.completion_status,
            "completed_exercises": completed_exercises,
            "total_exercises": total_exercises,
            "required_calories": daily.required_calories,
        }

    # Aggregate daily accuracy and session counts for progress over time (last 7 active days)
    by_day: dict[str, dict[str, Any]] = {}
    for sess in all_sessions:
        day_str = str(sess.date)
        bucket = by_day.setdefault(
            day_str,
            {"date": day_str, "sessions": 0, "accuracy_sum": 0.0, "minutes": 0.0},
        )
        bucket["sessions"] += 1
        bucket["accuracy_sum"] += float(sess.accuracy or 0.0)
        bucket["minutes"] += float(sess.duration_minutes or 0.0)

    progress_trend = [
        {
            "date": item["date"],
            "sessions": item["sessions"],
            "avg_accuracy": round(item["accuracy_sum"] / item["sessions"], 1),
            "duration_minutes": round(item["minutes"], 2),
        }
        for item in list(by_day.values())[:7]
    ]
    progress_trend.reverse()

    recent_sessions = []
    for sess in all_sessions[:20]:
        sess_calories = calculate_session_calories(
            sess.exercise_name, sess.duration_minutes, weight
        )
        recent_sessions.append(
            {
                "session_id": sess.session_id,
                "exercise_name": sess.exercise_name,
                "metric_type": get_exercise_metric_type(sess.exercise_name),
                "duration_minutes": round(float(sess.duration_minutes or 0.0), 2),
                "duration_seconds": round(float(sess.duration_minutes or 0.0) * 60.0, 1),
                "total_reps": int(sess.total_reps or 0),
                "correct_reps": int(sess.correct_reps or 0),
                "incorrect_reps": int(sess.incorrect_reps or 0),
                "accuracy": round(float(sess.accuracy or 0.0), 1),
                "calories_burned": round(sess_calories, 2),
                "date": str(sess.date),
                "start_time": sess.start_time.strftime("%H:%M:%S") if sess.start_time else "",
                "end_time": sess.end_time.strftime("%H:%M:%S") if sess.end_time else "",
            }
        )

    return {
        "streak": streak,
        "calories_burned": round(today_calories, 2),
        "calories_burned_today": round(today_calories, 2),
        "total_calories_burned": round(total_calories, 2),
        "today_workouts": len(today_sessions),
        "total_workouts": len(all_sessions),
        "total_sessions": len(all_sessions),
        "total_duration_minutes": round(total_duration, 2),
        "average_accuracy": round(avg_accuracy, 1),
        "today_plan": today_plan_summary,
        "progress_trend": progress_trend,
        "recent_sessions": recent_sessions,
    }
