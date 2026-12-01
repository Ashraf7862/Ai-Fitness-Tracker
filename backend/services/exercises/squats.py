from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    landmarks_visible,
    run_video_analysis,
)


def squat_logic(left_angle: float, right_angle: float, state: tuple) -> tuple:
    total, correct, incorrect, position = state
    if left_angle > 160 and right_angle > 160:
        position = "UP"

    if left_angle < 100 and right_angle < 100 and position == "UP":
        position = "DOWN"
        total += 1
        if 80 < left_angle < 100 and 80 < right_angle < 100:
            correct += 1
        else:
            incorrect += 1

    return total, correct, incorrect, position


class SquatAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Squats"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.position = "UP"
        self.attempted_descent = False
        self.shallow_attempts = 0
        self.asymmetry_warnings = 0

    def _analyze_landmarks(self, lm, dt: float) -> None:
        required = [
            int(PoseLandmark.LEFT_HIP),
            int(PoseLandmark.LEFT_KNEE),
            int(PoseLandmark.LEFT_ANKLE),
            int(PoseLandmark.RIGHT_HIP),
            int(PoseLandmark.RIGHT_KNEE),
            int(PoseLandmark.RIGHT_ANKLE),
        ]
        if not landmarks_visible(lm, required, 0.35):
            self.low_visibility_frames += 1
            self.status = "LOW VISIBILITY"
            self.feedback = "Step back so your hips, knees, and ankles are clearly visible."
            self.form_quality = "medium"
            return

        lh = get_point(lm, PoseLandmark.LEFT_HIP)
        lk = get_point(lm, PoseLandmark.LEFT_KNEE)
        la = get_point(lm, PoseLandmark.LEFT_ANKLE)
        rh = get_point(lm, PoseLandmark.RIGHT_HIP)
        rk = get_point(lm, PoseLandmark.RIGHT_KNEE)
        ra = get_point(lm, PoseLandmark.RIGHT_ANKLE)

        left_angle = calculate_angle(lh, lk, la)
        right_angle = calculate_angle(rh, rk, ra)
        avg = (left_angle + right_angle) / 2.0
        self.primary_angle = avg
        self.angles.append(avg)

        prev_total = self.total
        prev_correct = self.correct
        self.total, self.correct, self.incorrect, self.position = squat_logic(
            left_angle,
            right_angle,
            (self.total, self.correct, self.incorrect, self.position),
        )
        self.status = self.position

        if self.total > prev_total:
            self.attempted_descent = False
            if self.correct > prev_correct:
                self.feedback = "Rep completed! Great squat depth."
                self.form_quality = "good"
            else:
                self.feedback = "Too deep — control your squat around 80°–100° knee angle."
                self.form_quality = "poor"
            return

        if left_angle > 160 and right_angle > 160:
            if self.attempted_descent:
                self.shallow_attempts += 1
                self.feedback = "Lower your hips a little more before standing up."
                self.form_quality = "medium"
            else:
                self.feedback = "Good standing posture! Bend your knees to squat down."
                self.form_quality = "good"
            self.attempted_descent = False
        else:
            if self.position == "UP" and avg < 145:
                self.attempted_descent = True
            if abs(left_angle - right_angle) > 20:
                self.asymmetry_warnings += 1
                self.feedback = "Maintain your balance evenly across both legs."
                self.form_quality = "medium"
            elif self.position == "UP":
                self.feedback = "Lower your body a little more."
                self.form_quality = "medium"
            else:
                self.feedback = "Drive through your heels to stand back up."
                self.form_quality = "good"

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well, to_improve = super()._generate_coaching_notes(accuracy)
        if self.shallow_attempts > 0:
            to_improve.append(
                f"Detected {self.shallow_attempts} shallow squat attempt(s) — bend knees below 100°."
            )
        if self.asymmetry_warnings > 5:
            to_improve.append("Keep weight balanced evenly between your left and right legs.")
        elif self.total > 0 and self.asymmetry_warnings == 0:
            did_well.append("Kept left and right knee flexion well balanced.")
        return did_well, to_improve


def process_squat_video(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "squats",
        SquatAnalyzer(),
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
    )
