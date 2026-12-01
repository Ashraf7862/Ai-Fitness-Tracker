from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    landmarks_visible,
    run_video_analysis,
)


class MountainClimbersAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Mountain Climbers"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.left_state = "BACK"
        self.right_state = "BACK"
        self.step_count = 0
        self.left_good = False
        self.right_good = False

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
            self.feedback = "Show your side profile in a high plank position."
            self.form_quality = "medium"
            return

        l_angle = calculate_angle(
            get_point(lm, PoseLandmark.LEFT_HIP),
            get_point(lm, PoseLandmark.LEFT_KNEE),
            get_point(lm, PoseLandmark.LEFT_ANKLE),
        )
        r_angle = calculate_angle(
            get_point(lm, PoseLandmark.RIGHT_HIP),
            get_point(lm, PoseLandmark.RIGHT_KNEE),
            get_point(lm, PoseLandmark.RIGHT_ANKLE),
        )
        avg = (l_angle + r_angle) / 2.0
        self.primary_angle = min(l_angle, r_angle)
        self.angles.append(avg)

        moved = False
        if l_angle < 100 and self.left_state == "BACK":
            self.left_state = "FRONT"
            self.step_count += 1
            self.left_good = True
            moved = True
        if l_angle > 140:
            self.left_state = "BACK"

        if r_angle < 100 and self.right_state == "BACK":
            self.right_state = "FRONT"
            self.step_count += 1
            self.right_good = True
            moved = True
        if r_angle > 140:
            self.right_state = "BACK"

        if self.step_count >= 2:
            self.total += 1
            if self.left_good and self.right_good:
                self.correct += 1
                self.feedback = "Rep completed! Strong alternating knee drives."
                self.form_quality = "good"
            else:
                self.incorrect += 1
                self.feedback = "Drive each knee closer toward your chest."
                self.form_quality = "poor"
            self.step_count = 0
            self.left_good = False
            self.right_good = False
            self.status = "CYCLE COMPLETE"
            return

        self.status = "ACTIVE" if moved else "PLANK"
        if moved:
            self.feedback = "Movement detected correctly — switch legs quickly!"
            self.form_quality = "good"
        else:
            self.feedback = "Keep your back straight and drive knees alternately."
            self.form_quality = "good"


def process_mountain_video(uploaded_file) -> dict:
    return run_video_analysis(uploaded_file, "mountain_climbers", MountainClimbersAnalyzer())
