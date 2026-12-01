from __future__ import annotations

import os
import shutil
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np

from core.config import PROCESSED_VIDEOS_DIR

MODEL_PATH = Path(__file__).resolve().parent / "pose_landmarker_lite.task"

_USE_SOLUTIONS = hasattr(mp, "solutions") and hasattr(mp.solutions, "pose")

if _USE_SOLUTIONS:
    PoseLandmark = mp.solutions.pose.PoseLandmark
    POSE_CONNECTIONS: List[Tuple[int, int]] = [
        (int(a), int(b)) for a, b in mp.solutions.pose.POSE_CONNECTIONS
    ]
else:
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision as mp_vision

    PoseLandmark = mp_vision.PoseLandmark
    POSE_CONNECTIONS = [
        (int(c.start), int(c.end))
        for c in mp_vision.PoseLandmarksConnections.POSE_LANDMARKS
    ]


class InvalidVideoError(ValueError):
    """Raised when an uploaded file cannot be opened or decoded as a valid video."""


class NoPoseDetectedError(ValueError):
    """Raised when no human pose landmarks are detected in any frame of the video."""


def calculate_angle(a, b, c) -> float:
    """Calculate the interior angle (degrees) at vertex b given 2D points a, b, c."""
    a_arr, b_arr, c_arr = np.array(a), np.array(b), np.array(c)
    radians = np.arctan2(c_arr[1] - b_arr[1], c_arr[0] - b_arr[0]) - np.arctan2(
        a_arr[1] - b_arr[1], a_arr[0] - b_arr[0]
    )
    angle = abs(radians * 180.0 / np.pi)
    return float(360.0 - angle if angle > 180.0 else angle)


def get_point(landmarks, idx) -> list[float]:
    """Return [x, y] normalized coordinates for a pose landmark index or enum."""
    lm = landmarks[int(idx)]
    return [float(lm.x), float(lm.y)]


def get_visibility(landmarks, idx) -> float:
    """Return landmark visibility score in [0, 1], defaulting to 1.0 when omitted."""
    lm = landmarks[int(idx)]
    vis = getattr(lm, "visibility", None)
    if vis is not None:
        return float(vis)
    pres = getattr(lm, "presence", None)
    if pres is not None:
        return float(pres)
    return 1.0


def landmarks_visible(landmarks, indices: list[int], threshold: float = 0.4) -> bool:
    """Return True when all requested landmarks meet the visibility threshold."""
    return all(get_visibility(landmarks, idx) >= threshold for idx in indices)


def draw_pose_landmarks(frame: np.ndarray, landmarks) -> None:
    """Draw skeleton connections and joint keypoints onto a BGR frame in-place."""
    if not landmarks:
        return
    h, w = frame.shape[:2]
    points = []
    for lm in landmarks:
        px = int(max(0, min(w - 1, lm.x * w)))
        py = int(max(0, min(h - 1, lm.y * h)))
        points.append((px, py))

    for start_idx, end_idx in POSE_CONNECTIONS:
        if start_idx < len(points) and end_idx < len(points):
            cv2.line(frame, points[start_idx], points[end_idx], (245, 117, 66), 2)

    for px, py in points:
        cv2.circle(frame, (px, py), 4, (245, 66, 230), -1)


class PoseDetector:
    """Unified pose detector supporting both MediaPipe Tasks and legacy Solutions."""

    def __init__(
        self,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ):
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        self._detector = None
        self._last_timestamp_ms = -1

    def __enter__(self) -> "PoseDetector":
        if _USE_SOLUTIONS:
            self._detector = mp.solutions.pose.Pose(
                min_detection_confidence=self.min_detection_confidence,
                min_tracking_confidence=self.min_tracking_confidence,
            )
            self._detector.__enter__()
        else:
            if not MODEL_PATH.exists():
                raise FileNotFoundError(f"Pose model file not found at {MODEL_PATH}")
            base_options = mp_python.BaseOptions(model_asset_path=str(MODEL_PATH))
            options = mp_vision.PoseLandmarkerOptions(
                base_options=base_options,
                running_mode=mp_vision.RunningMode.VIDEO,
                min_pose_detection_confidence=self.min_detection_confidence,
                min_pose_presence_confidence=self.min_detection_confidence,
                min_tracking_confidence=self.min_tracking_confidence,
            )
            self._detector = mp_vision.PoseLandmarker.create_from_options(options)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._detector is not None:
            if _USE_SOLUTIONS:
                self._detector.__exit__(exc_type, exc_val, exc_tb)
            else:
                self._detector.close()
            self._detector = None

    def process(self, bgr_frame: np.ndarray, timestamp_ms: int):
        """Run pose estimation on a BGR frame and return 33 landmarks or None."""
        rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        if _USE_SOLUTIONS:
            res = self._detector.process(rgb)
            if res.pose_landmarks:
                return res.pose_landmarks.landmark
            return None

        ts = max(int(timestamp_ms), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = ts
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        res = self._detector.detect_for_video(mp_image, ts)
        if res.pose_landmarks and len(res.pose_landmarks) > 0:
            return res.pose_landmarks[0]
        return None


def grade_performance(accuracy: float, has_activity: bool) -> str:
    if not has_activity:
        return "Incomplete"
    if accuracy >= 85.0:
        return "Excellent"
    if accuracy >= 70.0:
        return "Good"
    if accuracy >= 50.0:
        return "Fair"
    return "Needs Improvement"


class BaseExerciseAnalyzer:
    """Shared stateful base class used by both live camera and video upload analysis."""

    exercise_name: str = ""
    metric_type: str = "reps"

    def __init__(self):
        self.total: int = 0
        self.correct: int = 0
        self.incorrect: int = 0
        self.good_frames: int = 0
        self.medium_frames: int = 0
        self.poor_frames: int = 0
        self.hold_seconds: float = 0.0
        self.good_hold_seconds: float = 0.0
        self.angles: list[float] = []
        self.frames_total: int = 0
        self.frames_with_pose: int = 0
        self.low_visibility_frames: int = 0
        self.status: str = "READY"
        self.feedback: str = "Position your body in camera view to begin."
        self.form_quality: str = "neutral"
        self.primary_angle: float = 0.0

    def process_frame(self, lm, dt: float = 0.04) -> dict:
        self.frames_total += 1
        if not lm:
            self.status = "NO PERSON"
            self.feedback = "Step back so your full body is visible in the camera."
            self.form_quality = "neutral"
            self.primary_angle = 0.0
            return self.current_state(pose_detected=False)

        self.frames_with_pose += 1
        self._analyze_landmarks(lm, max(0.001, dt))
        return self.current_state(pose_detected=True)

    def _analyze_landmarks(self, lm, dt: float) -> None:
        raise NotImplementedError

    def compute_accuracy(self) -> float:
        if self.metric_type == "hold":
            detected = self.good_frames + self.medium_frames + self.poor_frames
            return (self.good_frames / detected * 100.0) if detected > 0 else 0.0
        return (self.correct / self.total * 100.0) if self.total > 0 else 0.0

    def current_state(self, pose_detected: bool) -> dict:
        acc = self.compute_accuracy()
        return {
            "exercise": self.exercise_name,
            "metric_type": self.metric_type,
            "pose_detected": pose_detected,
            "total": int(self.total),
            "correct": int(self.correct),
            "incorrect": int(self.incorrect),
            "accuracy": round(float(acc), 1),
            "hold_seconds": round(float(self.hold_seconds), 2),
            "good_hold_seconds": round(float(self.good_hold_seconds), 2),
            "good_frames": int(self.good_frames),
            "medium_frames": int(self.medium_frames),
            "poor_frames": int(self.poor_frames),
            "status": self.status,
            "feedback": self.feedback,
            "form_quality": self.form_quality,
            "primary_angle": round(float(self.primary_angle), 1),
        }

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well: list[str] = []
        to_improve: list[str] = []

        if self.metric_type == "hold":
            if self.hold_seconds > 0:
                did_well.append(
                    f"Held the {self.exercise_name} posture for {self.hold_seconds:.1f}s ({self.good_hold_seconds:.1f}s in strong alignment)."
                )
            if accuracy >= 75.0:
                did_well.append(f"Maintained strong body alignment across {accuracy:.1f}% of tracked frames.")
            elif self.poor_frames > 0 or self.medium_frames > 0:
                to_improve.append("Keep your hips aligned with your shoulders and avoid sagging or lifting too high.")
            if self.hold_seconds < 10.0:
                to_improve.append("Work up gradually to longer steady holds while keeping your core engaged.")
        else:
            if self.total == 0:
                to_improve.append(
                    f"No full {self.exercise_name} repetitions were completed — move through the full range of motion cleanly."
                )
            else:
                if self.correct > 0:
                    did_well.append(
                        f"Completed {self.correct} of {self.total} repetitions with proper form ({accuracy:.1f}% accuracy)."
                    )
                if self.incorrect > 0:
                    to_improve.append(
                        f"{self.incorrect} repetition(s) fell outside the target form range — slow down and focus on full control."
                    )
                elif accuracy >= 85.0:
                    did_well.append("Consistent movement tempo and range of motion throughout the set.")

        if self.low_visibility_frames > max(5, int(self.frames_with_pose * 0.35)):
            to_improve.append("Adjust camera framing so key joints stay clearly visible throughout every movement.")

        if not did_well:
            did_well.append("Pose tracking stayed active during the session.")
        if not to_improve:
            to_improve.append("Great form! Gradually increase target repetitions or hold duration.")
        return did_well, to_improve

    def build_summary(
        self,
        duration_seconds: float,
        frames_total: Optional[int] = None,
        frames_with_pose: Optional[int] = None,
    ) -> dict:
        acc = round(float(self.compute_accuracy()), 1)
        f_total = self.frames_total if frames_total is None else frames_total
        f_pose = self.frames_with_pose if frames_with_pose is None else frames_with_pose
        avg_angle = sum(self.angles) / len(self.angles) if self.angles else 0.0
        has_activity = (self.hold_seconds > 0.5) if self.metric_type == "hold" else (self.total > 0)
        overall_perf = grade_performance(acc, has_activity)
        did_well, to_improve = self._generate_coaching_notes(acc)
        dur_sec = round(float(duration_seconds), 2)
        dur_min = max(0.01, round(dur_sec / 60.0, 4))

        return {
            "exercise": self.exercise_name,
            "metric_type": self.metric_type,
            "total": int(self.total),
            "correct": int(self.correct),
            "incorrect": int(self.incorrect),
            "accuracy": acc,
            "avg_angle": round(float(avg_angle), 1),
            "hold_seconds": round(float(self.hold_seconds), 2),
            "good_hold_seconds": round(float(self.good_hold_seconds), 2),
            "good_frames": int(self.good_frames),
            "medium_frames": int(self.medium_frames),
            "poor_frames": int(self.poor_frames),
            "frames_total": int(f_total),
            "frames_with_pose": int(f_pose),
            "duration_seconds": dur_sec,
            "duration_minutes": dur_min,
            "overall_performance": overall_perf,
            "did_well": did_well,
            "to_improve": to_improve,
        }


def _open_browser_video_writer(
    output_stem: str, fps: float, size: Tuple[int, int]
) -> Tuple[Optional[cv2.VideoWriter], Optional[Path]]:
    """Open a VideoWriter using the first working browser-playable codec."""
    PROCESSED_VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    candidates = [
        ("avc1", ".mp4"),
        ("VP80", ".webm"),
        ("VP90", ".webm"),
        ("mp4v", ".mp4"),
    ]
    for codec, ext in candidates:
        candidate_path = PROCESSED_VIDEOS_DIR / f"{output_stem}{ext}"
        writer = cv2.VideoWriter(
            str(candidate_path),
            cv2.VideoWriter_fourcc(*codec),
            fps,
            size,
        )
        if writer.isOpened():
            return writer, candidate_path
        writer.release()
        if candidate_path.exists():
            candidate_path.unlink(missing_ok=True)
    return None, None


class VideoSession:
    """Holds an open video reader, optional writer, and metadata for one analysis run."""

    def __init__(
        self,
        cap: cv2.VideoCapture,
        first_frame: np.ndarray,
        fps: float,
        width: int,
        height: int,
        resize_to: Optional[Tuple[int, int]],
        writer: Optional[cv2.VideoWriter],
        output_path: Optional[Path],
    ):
        self.cap = cap
        self._first_frame = first_frame
        self.fps = fps
        self.width = width
        self.height = height
        self.resize_to = resize_to
        self.writer = writer
        self.output_path = output_path
        self.frames_total = 0

    def iter_frames(self) -> Iterator[Tuple[int, np.ndarray]]:
        idx = 0
        pending = self._first_frame
        self._first_frame = None
        while pending is not None:
            frame = (
                cv2.resize(pending, self.resize_to)
                if self.resize_to is not None
                else pending
            )
            self.frames_total += 1
            yield idx, frame
            idx += 1
            ret, nxt = self.cap.read()
            pending = nxt if ret and nxt is not None and nxt.size > 0 else None

    def write_frame(self, frame: np.ndarray) -> None:
        if self.writer is not None:
            self.writer.write(frame)

    def finalized_output_path(self) -> Optional[str]:
        if self.writer is not None:
            self.writer.release()
            self.writer = None
        if self.output_path and self.output_path.exists() and self.output_path.stat().st_size > 0:
            return str(self.output_path)
        if self.output_path and self.output_path.exists():
            self.output_path.unlink(missing_ok=True)
        return None


@contextmanager
def open_video_session(
    file_or_path,
    exercise_slug: str,
    resize_to: Optional[Tuple[int, int]] = None,
) -> Iterator[VideoSession]:
    """Validate an uploaded video stream/path, prepare output VideoWriter, and clean temp input."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        if isinstance(file_or_path, (str, Path)):
            input_path = str(file_or_path)
        else:
            input_path = os.path.join(tmp_dir, "input_video.mp4")
            if hasattr(file_or_path, "seek"):
                try:
                    file_or_path.seek(0)
                except Exception:
                    pass
            with open(input_path, "wb") as dst:
                if hasattr(file_or_path, "read"):
                    shutil.copyfileobj(file_or_path, dst)
                else:
                    raise InvalidVideoError("Unsupported video input object.")

        if not os.path.exists(input_path) or os.path.getsize(input_path) == 0:
            raise InvalidVideoError("Uploaded video file is empty.")

        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            cap.release()
            raise InvalidVideoError("Could not decode the uploaded file as a video.")

        ret, first_frame = cap.read()
        if not ret or first_frame is None or first_frame.size == 0:
            cap.release()
            raise InvalidVideoError("Uploaded video contains no readable frames.")

        raw_fps = cap.get(cv2.CAP_PROP_FPS)
        fps = float(raw_fps) if raw_fps and 1.0 <= raw_fps <= 120.0 else 25.0

        if resize_to is not None:
            width, height = resize_to
        else:
            height, width = first_frame.shape[:2]

        if width <= 0 or height <= 0:
            cap.release()
            raise InvalidVideoError("Uploaded video has invalid frame dimensions.")

        output_stem = f"{exercise_slug}_{uuid.uuid4().hex[:12]}"
        writer, output_path = _open_browser_video_writer(output_stem, fps, (width, height))

        session = VideoSession(
            cap=cap,
            first_frame=first_frame,
            fps=fps,
            width=width,
            height=height,
            resize_to=resize_to,
            writer=writer,
            output_path=output_path,
        )
        try:
            yield session
        except Exception:
            if session.writer is not None:
                session.writer.release()
                session.writer = None
            if session.output_path and session.output_path.exists():
                session.output_path.unlink(missing_ok=True)
            raise
        finally:
            if session.writer is not None:
                session.writer.release()
                session.writer = None
            cap.release()


def _draw_video_overlay(img: np.ndarray, state: dict) -> None:
    quality = state.get("form_quality", "neutral")
    color = (
        (0, 220, 0)
        if quality == "good"
        else (0, 215, 255)
        if quality == "medium"
        else (0, 0, 255)
        if quality == "poor"
        else (255, 255, 255)
    )
    if state.get("metric_type") == "hold":
        cv2.putText(img, state["status"], (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.1, color, 3)
        cv2.putText(img, f"Hold: {state['hold_seconds']:.1f}s", (30, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
        cv2.putText(img, f"Acc: {state['accuracy']:.1f}%", (30, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 0), 2)
    else:
        cv2.putText(img, f"Reps: {state['total']}", (30, 45), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(img, f"Correct: {state['correct']}", (30, 85), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 200, 0), 2)
        cv2.putText(img, f"Incorrect: {state['incorrect']}", (30, 125), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        cv2.putText(img, f"Acc: {state['accuracy']:.1f}%", (30, 165), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)

    if state.get("primary_angle", 0) > 0:
        w = img.shape[1]
        cv2.putText(
            img,
            f"Angle: {int(state['primary_angle'])}",
            (max(20, w - 230), 45),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (255, 255, 255),
            2,
        )


def run_video_analysis(
    uploaded_file,
    exercise_slug: str,
    analyzer: BaseExerciseAnalyzer,
    resize_to: Optional[Tuple[int, int]] = None,
    min_detection_confidence: float = 0.5,
    min_tracking_confidence: float = 0.5,
) -> dict:
    """Shared recorded-video analysis pipeline powered by any BaseExerciseAnalyzer."""
    with open_video_session(uploaded_file, exercise_slug, resize_to=resize_to) as session:
        dt = 1.0 / session.fps
        with PoseDetector(min_detection_confidence, min_tracking_confidence) as detector:
            for idx, frame in session.iter_frames():
                timestamp_ms = int(idx * 1000 / session.fps)
                lm = detector.process(frame, timestamp_ms)
                img = frame.copy()
                state = analyzer.process_frame(lm, dt=dt)
                if lm:
                    draw_pose_landmarks(img, lm)
                _draw_video_overlay(img, state)
                session.write_frame(img)

        if analyzer.frames_with_pose == 0:
            raise NoPoseDetectedError(
                "No human pose was detected in the uploaded video. "
                "Ensure your body is clearly visible in frame and try again."
            )

        output_path = session.finalized_output_path()
        duration_seconds = session.frames_total / session.fps
        summary = analyzer.build_summary(
            duration_seconds=duration_seconds,
            frames_total=session.frames_total,
            frames_with_pose=analyzer.frames_with_pose,
        )
        summary["output_path"] = output_path
        return summary
