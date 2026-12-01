from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    landmarks_visible,
    run_video_analysis,
)


class LungesAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Lunges"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.state = "UP"
        self.min_angle = 180.0
        self.shallow_reps = 0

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
            self.feedback = "Step back so your hips, knees, and ankles are visible."
            self.form_quality = "medium"
            return

        lh = get_point(lm, PoseLandmark.LEFT_HIP)
        lk = get_point(lm, PoseLandmark.LEFT_KNEE)
        la = get_point(lm, PoseLandmark.LEFT_ANKLE)
        rh = get_point(lm, PoseLandmark.RIGHT_HIP)
        rk = get_point(lm, PoseLandmark.RIGHT_KNEE)
        ra = get_point(lm, PoseLandmark.RIGHT_ANKLE)

        l_angle = calculate_angle(lh, lk, la)
        r_angle = calculate_angle(rh, rk, ra)
        active_angle = min(l_angle, r_angle)
        self.primary_angle = active_angle
        self.angles.append(active_angle)

        if active_angle < 120:
            self.state = "DOWN"
            if active_angle < self.min_angle:
                self.min_angle = active_angle
            self.status = "DOWN"
            if self.min_angle > 100:
                self.feedback = "Lower your body a little more toward a 90° knee bend."
                self.form_quality = "medium"
            else:
                self.feedback = "Good lunge depth! Push back up cleanly."
                self.form_quality = "good"
            return

        if active_angle > 150 and self.state == "DOWN":
            self.state = "UP"
            self.status = "UP"
            self.total += 1
            if 70 <= self.min_angle <= 100:
                self.correct += 1
                self.feedback = "Rep completed! Strong lunge depth."
                self.form_quality = "good"
            else:
                self.incorrect += 1
                if self.min_angle > 100:
                    self.shallow_reps += 1
                    self.feedback = "Incorrect lunge depth — lower deeper toward 90°."
                else:
                    self.feedback = "Avoid dropping too low — control your knee near 90°."
                self.form_quality = "poor"
            self.min_angle = 180.0
            return

        self.status = self.state
        if self.state == "UP":
            self.feedback = "Step forward and bend both knees smoothly."
            self.form_quality = "good"
        else:
            self.feedback = "Push through your front heel to return upright."
            self.form_quality = "good"

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well, to_improve = super()._generate_coaching_notes(accuracy)
        if self.shallow_reps > 0:
            to_improve.append("Sink slightly deeper into each lunge so your knee bends between 70° and 100°.")
        return did_well, to_improve


def process_lunges_video(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "lunges",
        LungesAnalyzer(),
        resize_to=(960, 540),
    )
