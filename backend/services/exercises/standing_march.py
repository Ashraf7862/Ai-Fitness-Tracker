from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    get_point,
    landmarks_visible,
    run_video_analysis,
)


class StandingMarchAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Standing March"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.state = "DOWN"
        self.has_left = False
        self.has_right = False
        self.left_good = False
        self.right_good = False

    def _analyze_landmarks(self, lm, dt: float) -> None:
        required = [
            int(PoseLandmark.LEFT_HIP),
            int(PoseLandmark.RIGHT_HIP),
            int(PoseLandmark.LEFT_KNEE),
            int(PoseLandmark.RIGHT_KNEE),
        ]
        if not landmarks_visible(lm, required, 0.35):
            self.low_visibility_frames += 1
            self.status = "LOW VISIBILITY"
            self.feedback = "Step back so your hips and knees are clearly visible."
            self.form_quality = "medium"
            return

        lh = get_point(lm, PoseLandmark.LEFT_HIP)
        rh = get_point(lm, PoseLandmark.RIGHT_HIP)
        lk = get_point(lm, PoseLandmark.LEFT_KNEE)
        rk = get_point(lm, PoseLandmark.RIGHT_KNEE)

        left_up = lk[1] < lh[1] + 0.1
        right_up = rk[1] < rh[1] + 0.1
        left_high = lk[1] < lh[1] + 0.05
        right_high = rk[1] < rh[1] + 0.05

        if left_up:
            self.has_left = True
            if left_high:
                self.left_good = True

        if right_up:
            self.has_right = True
            if right_high:
                self.right_good = True

        if not left_up and not right_up:
            if self.state == "UP" or (self.has_left and self.has_right):
                if self.has_left and self.has_right:
                    self.total += 1
                    if self.left_good and self.right_good:
                        self.correct += 1
                        self.feedback = "Rep completed! Good knee lift height."
                        self.form_quality = "good"
                    else:
                        self.incorrect += 1
                        self.feedback = "Lift both knees closer to hip height."
                        self.form_quality = "poor"
                    self.has_left = self.has_right = False
                    self.left_good = self.right_good = False
                    self.state = "DOWN"
                    self.status = "DOWN"
                    return
            self.state = "DOWN"
            self.status = "DOWN"
            if self.has_left and not self.has_right:
                self.feedback = "Now lift your right knee up toward your hip."
            elif self.has_right and not self.has_left:
                self.feedback = "Now lift your left knee up toward your hip."
            else:
                self.feedback = "Maintain your balance and march alternating knees."
            self.form_quality = "good"
        else:
            self.state = "UP"
            self.status = "MARCHING"
            if (left_up and left_high) or (right_up and right_high):
                self.feedback = "Movement detected correctly — good knee height!"
                self.form_quality = "good"
            else:
                self.feedback = "Lift your knee a little higher toward hip level."
                self.form_quality = "medium"


def process_standing_march(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "standing_march",
        StandingMarchAnalyzer(),
        resize_to=(960, 540),
    )
