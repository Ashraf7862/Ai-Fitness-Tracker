import json
import logging
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

import models
from api.dependencies import get_current_user, get_user_from_token
from core.config import PROCESSED_VIDEOS_DIR
from database import SessionLocal, get_db
from services.exercises import (
    EXERCISE_PROCESSORS,
    create_exercise_analyzer,
    get_exercise_metric_type,
    get_exercise_processor,
    resolve_exercise_name,
)
from services.exercises.pose_utils import (
    POSE_CONNECTIONS,
    InvalidVideoError,
    NoPoseDetectedError,
    PoseDetector,
)
from services.workout_generator import generate_workout_plan

logger = logging.getLogger(__name__)
router = APIRouter()

_SAFE_FILENAME_RE = re.compile(r"^[a-zA-Z0-9_.-]+$")


def _get_active_daily_plan(user_id: int, db: Session, target_date: date):
    plan = (
        db.query(models.WorkoutPlan)
        .filter(
            models.WorkoutPlan.user_id == user_id,
            models.WorkoutPlan.start_date <= target_date,
            models.WorkoutPlan.end_date >= target_date,
        )
        .order_by(models.WorkoutPlan.plan_id.desc())
        .first()
    )
    if not plan:
        return None, None

    daily = (
        db.query(models.DailyPlan)
        .filter(
            models.DailyPlan.plan_id == plan.plan_id,
            models.DailyPlan.date == target_date,
        )
        .first()
    )
    return plan, daily


def _enrich_daily_exercises(
    daily: models.DailyPlan,
    user_id: int,
    db: Session,
) -> tuple[list[dict[str, Any]], int, int]:
    raw_exercises = json.loads(daily.exercises) if daily.exercises else []
    sessions = (
        db.query(models.WorkoutSession)
        .filter(
            models.WorkoutSession.user_id == user_id,
            models.WorkoutSession.date == daily.date,
        )
        .all()
    )

    stats_by_exercise: dict[str, dict[str, Any]] = {}
    for sess in sessions:
        key = (resolve_exercise_name(sess.exercise_name) or sess.exercise_name).lower()
        entry = stats_by_exercise.setdefault(
            key,
            {
                "sessions_count": 0,
                "logged_reps": 0,
                "logged_correct_reps": 0,
                "logged_duration_seconds": 0.0,
                "best_accuracy": 0.0,
            },
        )
        entry["sessions_count"] += 1
        entry["logged_reps"] += int(sess.total_reps or 0)
        entry["logged_correct_reps"] += int(sess.correct_reps or 0)
        entry["logged_duration_seconds"] += float(sess.duration_minutes or 0.0) * 60.0
        entry["best_accuracy"] = max(entry["best_accuracy"], float(sess.accuracy or 0.0))

    enriched = []
    completed_count = 0
    for ex in raw_exercises:
        name = ex.get("name", "")
        canonical = resolve_exercise_name(name)
        supported = canonical is not None
        metric_type = get_exercise_metric_type(canonical or name)
        key = (canonical or name).lower()
        stats = stats_by_exercise.get(
            key,
            {
                "sessions_count": 0,
                "logged_reps": 0,
                "logged_correct_reps": 0,
                "logged_duration_seconds": 0.0,
                "best_accuracy": 0.0,
            },
        )

        target = float(ex.get("target") or 0)
        ex_type = ex.get("type", "reps")
        if ex_type == "time" or metric_type == "hold":
            is_completed = stats["logged_duration_seconds"] >= target and stats["sessions_count"] > 0
        else:
            is_completed = stats["logged_reps"] >= target and stats["sessions_count"] > 0

        if is_completed:
            completed_count += 1

        enriched.append(
            {
                **ex,
                "supported": supported,
                "metric_type": metric_type,
                "sessions_count": stats["sessions_count"],
                "logged_reps": stats["logged_reps"],
                "logged_correct_reps": stats["logged_correct_reps"],
                "logged_duration_seconds": round(stats["logged_duration_seconds"], 1),
                "best_accuracy": round(stats["best_accuracy"], 1),
                "completed": is_completed,
            }
        )

    return enriched, completed_count, len(enriched)


def _format_daily_response(
    daily: models.DailyPlan,
    plan: models.WorkoutPlan,
    user_id: int,
    db: Session,
) -> dict[str, Any]:
    exercises, completed_count, total_count = _enrich_daily_exercises(daily, user_id, db)
    return {
        "day_id": daily.day_id,
        "plan_id": plan.plan_id,
        "goal": plan.goal,
        "total_days": plan.total_days,
        "start_date": plan.start_date,
        "end_date": plan.end_date,
        "date": daily.date,
        "completion_status": daily.completion_status,
        "required_duration": daily.required_duration,
        "required_calories": daily.required_calories,
        "completed_exercises": completed_count,
        "total_exercises": total_count,
        "exercises": exercises,
    }


def _record_workout_session(
    db: Session,
    user_id: int,
    exercise_name: str,
    result: dict[str, Any],
) -> tuple[models.WorkoutSession, bool, int, int]:
    end_dt = datetime.utcnow()
    start_dt = end_dt - timedelta(seconds=float(result["duration_seconds"]))
    today = date.today()

    session_record = models.WorkoutSession(
        user_id=user_id,
        exercise_name=exercise_name,
        duration_minutes=result["duration_minutes"],
        total_reps=result["total"],
        correct_reps=result["correct"],
        incorrect_reps=result["incorrect"],
        accuracy=result["accuracy"],
        date=today,
        start_time=start_dt.time(),
        end_time=end_dt.time(),
    )
    db.add(session_record)
    db.commit()
    db.refresh(session_record)

    daily_plan_completed = False
    completed_exercises = 0
    total_exercises = 0
    _, daily = _get_active_daily_plan(user_id, db, today)
    if daily:
        _, completed_exercises, total_exercises = _enrich_daily_exercises(daily, user_id, db)
        if total_exercises > 0 and completed_exercises >= total_exercises:
            daily.completion_status = "Completed"
            db.commit()
            daily_plan_completed = True
        else:
            daily_plan_completed = daily.completion_status == "Completed"

    return session_record, daily_plan_completed, completed_exercises, total_exercises


@router.get("/supported-exercises")
def list_supported_exercises() -> dict[str, Any]:
    return {
        "exercises": [
            {"name": name, "metric_type": meta["metric_type"], "supports_live": True}
            for name, meta in EXERCISE_PROCESSORS.items()
        ]
    }


@router.get("/daily")
def get_daily_plan(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    today = date.today()
    plan, daily = _get_active_daily_plan(current_user.id, db, today)

    if not plan:
        raise HTTPException(status_code=404, detail="No active workout plan found")
    if not daily:
        raise HTTPException(status_code=404, detail="No daily plan scheduled for today")

    return _format_daily_response(daily, plan, current_user.id, db)


@router.post("/regenerate")
def regenerate_workout_plan(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    try:
        plan = generate_workout_plan(current_user.id, db, force_regenerate=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _, daily = _get_active_daily_plan(current_user.id, db, date.today())
    if not plan or not daily:
        raise HTTPException(status_code=500, detail="Failed to regenerate daily workout plan.")

    return _format_daily_response(daily, plan, current_user.id, db)


@router.post("/complete/{day_id}")
def complete_daily_plan(
    day_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    daily = (
        db.query(models.DailyPlan)
        .join(models.WorkoutPlan)
        .filter(
            models.DailyPlan.day_id == day_id,
            models.WorkoutPlan.user_id == current_user.id,
        )
        .first()
    )
    if not daily:
        raise HTTPException(status_code=404, detail="Daily plan not found")

    _, completed_count, total_count = _enrich_daily_exercises(daily, current_user.id, db)
    if total_count == 0 or completed_count < total_count:
        raise HTTPException(
            status_code=400,
            detail=f"Daily workout is not complete yet ({completed_count}/{total_count} exercises completed).",
        )

    daily.completion_status = "Completed"
    db.commit()
    return {"message": "Plan marked as completed", "day_id": daily.day_id}


@router.websocket("/live/{exercise_name}")
async def live_exercise_ws(
    websocket: WebSocket,
    exercise_name: str,
    token: str = Query(default=""),
):
    await websocket.accept()

    db = SessionLocal()
    try:
        user = get_user_from_token(token, db)
        user_id = user.id if user else None
    finally:
        db.close()

    if user_id is None:
        await websocket.send_json({"type": "error", "message": "Authentication required."})
        await websocket.close(code=1008)
        return

    canonical_name = resolve_exercise_name(exercise_name)
    analyzer = create_exercise_analyzer(exercise_name)
    if not canonical_name or analyzer is None:
        await websocket.send_json(
            {"type": "error", "message": f"Unsupported exercise '{exercise_name}'."}
        )
        await websocket.close(code=1008)
        return

    session_start = time.monotonic()
    last_frame_ts = None

    try:
        with PoseDetector(0.5, 0.5) as detector:
            await websocket.send_json(
                {
                    "type": "ready",
                    "exercise": canonical_name,
                    "metric_type": analyzer.metric_type,
                    "connections": POSE_CONNECTIONS,
                }
            )

            while True:
                msg = await websocket.receive()
                if msg["type"] == "websocket.disconnect":
                    break

                if msg.get("bytes"):
                    raw_bytes = msg["bytes"]
                    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
                    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    now = time.monotonic()
                    dt = (
                        min(0.5, max(0.01, now - last_frame_ts))
                        if last_frame_ts is not None
                        else 0.05
                    )
                    last_frame_ts = now

                    if frame is None or frame.size == 0:
                        state = analyzer.current_state(pose_detected=False)
                        await websocket.send_json(
                            {
                                "type": "frame_result",
                                "landmarks": None,
                                "elapsed_seconds": round(now - session_start, 1),
                                **state,
                            }
                        )
                        continue

                    ts_ms = int((now - session_start) * 1000)
                    lm = detector.process(frame, ts_ms)
                    state = analyzer.process_frame(lm, dt=dt)
                    serialized_landmarks = (
                        [[round(float(p.x), 4), round(float(p.y), 4)] for p in lm]
                        if lm
                        else None
                    )
                    await websocket.send_json(
                        {
                            "type": "frame_result",
                            "landmarks": serialized_landmarks,
                            "elapsed_seconds": round(now - session_start, 1),
                            **state,
                        }
                    )

                elif msg.get("text"):
                    try:
                        payload = json.loads(msg["text"])
                    except Exception:
                        payload = {}

                    if payload.get("action") == "stop":
                        duration_seconds = round(time.monotonic() - session_start, 2)
                        summary = analyzer.build_summary(duration_seconds=duration_seconds)

                        has_valid_activity = (
                            analyzer.frames_with_pose > 0
                            and (
                                analyzer.total > 0
                                or (analyzer.metric_type == "hold" and analyzer.hold_seconds >= 1.0)
                            )
                        )

                        if has_valid_activity:
                            save_db = SessionLocal()
                            try:
                                sess_rec, daily_done, comp_ex, tot_ex = _record_workout_session(
                                    save_db, user_id, canonical_name, summary
                                )
                                summary["saved"] = True
                                summary["session_id"] = sess_rec.session_id
                                summary["daily_plan_completed"] = daily_done
                                summary["completed_exercises"] = comp_ex
                                summary["total_exercises"] = tot_ex
                                summary["save_note"] = "Live workout session saved to your history."
                            finally:
                                save_db.close()
                        else:
                            summary["saved"] = False
                            summary["session_id"] = None
                            summary["daily_plan_completed"] = False
                            summary["save_note"] = (
                                "No completed repetitions or hold duration were detected, "
                                "so no workout session was saved."
                            )

                        await websocket.send_json({"type": "summary", **summary})
                        await websocket.close(code=1000)
                        break

    except WebSocketDisconnect:
        logger.info("Live WebSocket disconnected for user %s (%s)", user_id, canonical_name)
    except Exception as exc:
        logger.exception("Live WebSocket error for %s: %s", canonical_name, exc)
        try:
            await websocket.send_json(
                {"type": "error", "message": "Live pose analysis encountered an error."}
            )
            await websocket.close(code=1011)
        except Exception:
            pass


@router.post("/upload_video/{exercise_name}")
def upload_video(
    exercise_name: str,
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    canonical_name = resolve_exercise_name(exercise_name)
    processor = get_exercise_processor(exercise_name)
    if not canonical_name or processor is None:
        supported = ", ".join(EXERCISE_PROCESSORS.keys())
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported exercise '{exercise_name}'. Supported exercises: {supported}.",
        )

    try:
        result = processor(file.file)
    except InvalidVideoError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except NoPoseDetectedError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Video processing error for exercise %s", canonical_name)
        raise HTTPException(status_code=500, detail=f"Failed to analyze {canonical_name} video.") from exc
    finally:
        try:
            file.file.close()
        except Exception:
            pass

    session_record, daily_plan_completed, completed_exercises, total_exercises = _record_workout_session(
        db, current_user.id, canonical_name, result
    )

    video_url = None
    if result.get("output_path"):
        video_filename = Path(result["output_path"]).name
        video_url = f"/api/workout/video/{video_filename}"

    return {
        "session_id": session_record.session_id,
        "exercise": canonical_name,
        "metric_type": result["metric_type"],
        "total": result["total"],
        "correct": result["correct"],
        "incorrect": result["incorrect"],
        "accuracy": result["accuracy"],
        "avg_angle": result["avg_angle"],
        "hold_seconds": result["hold_seconds"],
        "good_hold_seconds": result["good_hold_seconds"],
        "good_frames": result["good_frames"],
        "medium_frames": result["medium_frames"],
        "poor_frames": result["poor_frames"],
        "frames_total": result["frames_total"],
        "frames_with_pose": result["frames_with_pose"],
        "duration_seconds": result["duration_seconds"],
        "duration_minutes": result["duration_minutes"],
        "overall_performance": result.get("overall_performance"),
        "did_well": result.get("did_well", []),
        "to_improve": result.get("to_improve", []),
        "saved": True,
        "video_url": video_url,
        "daily_plan_completed": daily_plan_completed,
        "completed_exercises": completed_exercises,
        "total_exercises": total_exercises,
        "message": "Exercise analyzed and recorded successfully.",
    }


@router.get("/video/{filename}")
def get_processed_video(filename: str):
    if not _SAFE_FILENAME_RE.match(filename):
        raise HTTPException(status_code=400, detail="Invalid video filename.")

    base_dir = PROCESSED_VIDEOS_DIR.resolve()
    file_path = (base_dir / filename).resolve()
    if file_path.parent != base_dir or not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Processed video not found.")

    media_type = "video/webm" if file_path.suffix.lower() == ".webm" else "video/mp4"
    return FileResponse(path=str(file_path), media_type=media_type, filename=filename)
