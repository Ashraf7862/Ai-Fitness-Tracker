from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    get_visibility,
    run_video_analysis,
)

UP_THRESHOLD = 145
DOWN_THRESHOLD = 155
GOOD_DEPTH = 135


def _get_best_side(lm) -> tuple[int, int, int]:
    left_vis = get_visibility(lm, PoseLandmark.LEFT_SHOULDER) + get_visibility(lm, PoseLandmark.LEFT_HIP)
    right_vis = get_visibility(lm, PoseLandmark.RIGHT_SHOULDER) + get_visibility(lm, PoseLandmark.RIGHT_HIP)
    if left_vis > right_vis:
        return int(PoseLandmark.LEFT_EAR), int(PoseLandmark.LEFT_SHOULDER), int(PoseLandmark.LEFT_HIP)
    return int(PoseLandmark.RIGHT_EAR), int(PoseLandmark.RIGHT_SHOULDER), int(PoseLandmark.RIGHT_HIP)


class CrunchesAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Crunches"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.state = "DOWN"
        self.rep_started = False
        self.min_angle = 999.0

    def _analyze_landmarks(self, lm, dt: float) -> None:
        e, s, h = _get_best_side(lm)
        if get_visibility(lm, s) < 0.4 or get_visibility(lm, h) < 0.4:
            self.low_visibility_frames += 1
            self.status = "LOW VISIBILITY"
            self.feedback = "Position your side profile clearly on the floor."
            self.form_quality = "medium"
            return

        ear = get_point(lm, e)
        shoulder = get_point(lm, s)
        hip = get_point(lm, h)

        angle = calculate_angle(ear, shoulder, hip)
        self.primary_angle = angle
        self.angles.append(angle)

        if self.state == "DOWN":
            if angle < UP_THRESHOLD:
                self.state = "UP"
                self.rep_started = True
                self.min_angle = angle
                self.status = "UP"
                self.feedback = "Curl higher — tighten your core."
                self.form_quality = "good" if angle < GOOD_DEPTH else "medium"
            else:
                self.status = "DOWN"
                self.feedback = "Ready — lift your shoulders smoothly off the floor."
                self.form_quality = "neutral"
        elif self.state == "UP":
            self.min_angle = min(self.min_angle, angle)
            if angle > DOWN_THRESHOLD:
                if self.rep_started:
                    self.total += 1
                    if self.min_angle < GOOD_DEPTH:
                        self.correct += 1
                        self.feedback = "Rep completed! Good abdominal crunch depth."
                        self.form_quality = "good"
                    else:
                        self.incorrect += 1
                        self.feedback = "Curl slightly higher at the top of the crunch."
                        self.form_quality = "poor"
                self.state = "DOWN"
                self.status = "DOWN"
                self.rep_started = False
                self.min_angle = 999.0
            else:
                self.status = "UP"
                self.feedback = (
                    "Great squeeze! Lower slowly back down."
                    if self.min_angle < GOOD_DEPTH
                    else "Lift your shoulders a little higher."
                )
                self.form_quality = "good" if self.min_angle < GOOD_DEPTH else "medium"


def process_crunch_video(uploaded_file) -> dict:
    return run_video_analysis(uploaded_file, "crunches", CrunchesAnalyzer())
