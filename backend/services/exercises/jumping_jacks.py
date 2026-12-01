from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    get_point,
    landmarks_visible,
    run_video_analysis,
)


class JumpingJacksAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Jumping Jacks"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.state = "DOWN"
        self.narrow_stance_reps = 0

    def _analyze_landmarks(self, lm, dt: float) -> None:
        required = [
            int(PoseLandmark.LEFT_SHOULDER),
            int(PoseLandmark.RIGHT_SHOULDER),
            int(PoseLandmark.LEFT_WRIST),
            int(PoseLandmark.RIGHT_WRIST),
            int(PoseLandmark.LEFT_ANKLE),
            int(PoseLandmark.RIGHT_ANKLE),
        ]
        if not landmarks_visible(lm, required, 0.35):
            self.low_visibility_frames += 1
            self.status = "LOW VISIBILITY"
            self.feedback = "Step back so your full body from head to feet is visible."
            self.form_quality = "medium"
            return

        ls = get_point(lm, PoseLandmark.LEFT_SHOULDER)
        rs = get_point(lm, PoseLandmark.RIGHT_SHOULDER)
        lw = get_point(lm, PoseLandmark.LEFT_WRIST)
        rw = get_point(lm, PoseLandmark.RIGHT_WRIST)
        la = get_point(lm, PoseLandmark.LEFT_ANKLE)
        ra = get_point(lm, PoseLandmark.RIGHT_ANKLE)

        hands_up = lw[1] < ls[1] and rw[1] < rs[1]
        hands_down = lw[1] > ls[1] and rw[1] > rs[1]
        leg_dist = abs(la[0] - ra[0])
        legs_apart = leg_dist > 0.25
        legs_together = leg_dist < 0.15
        form_good = leg_dist > 0.30

        if hands_down and legs_together:
            self.state = "DOWN"
            self.status = "DOWN"
            self.feedback = "Ready — jump out and raise both arms overhead."
            self.form_quality = "good"
            return

        if hands_up and legs_apart and self.state == "DOWN":
            self.state = "UP"
            self.status = "UP"
            self.total += 1
            if form_good:
                self.correct += 1
                self.feedback = "Rep completed! Full arm and leg extension."
                self.form_quality = "good"
            else:
                self.incorrect += 1
                self.narrow_stance_reps += 1
                self.feedback = "Step or jump feet slightly wider for full range."
                self.form_quality = "medium"
            return

        self.status = self.state
        if hands_up and not legs_apart:
            self.feedback = "Spread your feet wider as you raise your arms."
            self.form_quality = "medium"
        elif legs_apart and not hands_up:
            self.feedback = "Extend your arms fully overhead."
            self.form_quality = "medium"
        elif self.state == "UP":
            self.feedback = "Return arms to your sides and feet together."
            self.form_quality = "good"
        else:
            self.feedback = "Movement detected — bring arms overhead and feet apart."
            self.form_quality = "good"

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well, to_improve = super()._generate_coaching_notes(accuracy)
        if self.narrow_stance_reps > 0:
            to_improve.append("Jump slightly wider with your feet at the top of each jumping jack.")
        return did_well, to_improve


def process_jumping_jacks(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "jumping_jacks",
        JumpingJacksAnalyzer(),
        resize_to=(960, 540),
    )
