from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    get_visibility,
    landmarks_visible,
    run_video_analysis,
)


class PushupAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Push-ups"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.position = "UP"
        self.attempted_descent = False
        self.shallow_attempts = 0
        self.asymmetry_warnings = 0
        self.alignment_warnings = 0

    def _analyze_landmarks(self, lm, dt: float) -> None:
        required = [
            int(PoseLandmark.LEFT_SHOULDER),
            int(PoseLandmark.LEFT_ELBOW),
            int(PoseLandmark.LEFT_WRIST),
            int(PoseLandmark.RIGHT_SHOULDER),
            int(PoseLandmark.RIGHT_ELBOW),
            int(PoseLandmark.RIGHT_WRIST),
        ]
        if not landmarks_visible(lm, required, 0.35):
            self.low_visibility_frames += 1
            self.status = "LOW VISIBILITY"
            self.feedback = "Position your upper body and both arms clearly in frame."
            self.form_quality = "medium"
            return

        ls = get_point(lm, PoseLandmark.LEFT_SHOULDER)
        le = get_point(lm, PoseLandmark.LEFT_ELBOW)
        lw = get_point(lm, PoseLandmark.LEFT_WRIST)
        rs = get_point(lm, PoseLandmark.RIGHT_SHOULDER)
        re = get_point(lm, PoseLandmark.RIGHT_ELBOW)
        rw = get_point(lm, PoseLandmark.RIGHT_WRIST)

        la = calculate_angle(ls, le, lw)
        ra = calculate_angle(rs, re, rw)
        avg = (la + ra) / 2.0
        self.primary_angle = avg
        self.angles.append(avg)

        # Optional back alignment check when hip & ankle are visible
        back_sag = False
        if landmarks_visible(
            lm,
            [int(PoseLandmark.LEFT_HIP), int(PoseLandmark.LEFT_ANKLE)],
            0.4,
        ):
            hip_angle = calculate_angle(
                ls,
                get_point(lm, PoseLandmark.LEFT_HIP),
                get_point(lm, PoseLandmark.LEFT_ANKLE),
            )
            if hip_angle < 150:
                back_sag = True
                self.alignment_warnings += 1

        if la > 160 and ra > 160:
            if self.position == "UP" and self.attempted_descent:
                self.shallow_attempts += 1
                self.feedback = "Lower your chest closer to the floor for a full rep."
                self.form_quality = "medium"
            elif back_sag:
                self.feedback = "Keep your back straight and core tight."
                self.form_quality = "medium"
            else:
                self.feedback = "Good posture! Lower smoothly to begin your push-up."
                self.form_quality = "good"
            self.position = "UP"
            self.attempted_descent = False
            self.status = "UP"
            return

        if la < 90 and ra < 90 and self.position == "UP":
            self.total += 1
            self.position = "DOWN"
            self.attempted_descent = False
            self.status = "DOWN"
            if 70 <= la <= 100 and 70 <= ra <= 100:
                self.correct += 1
                self.feedback = "Rep completed! Strong push-up depth."
                self.form_quality = "good"
            else:
                self.incorrect += 1
                self.feedback = "Too deep — aim for a controlled 70°–100° elbow bend."
                self.form_quality = "poor"
            return

        if self.position == "UP" and avg < 145:
            self.attempted_descent = True

        self.status = self.position
        if back_sag:
            self.feedback = "Keep your back straight — engage your core."
            self.form_quality = "medium"
        elif abs(la - ra) > 22:
            self.asymmetry_warnings += 1
            self.feedback = "Keep both arms balanced as you press."
            self.form_quality = "medium"
        elif self.position == "UP":
            self.feedback = "Lower your body a little more."
            self.form_quality = "medium"
        else:
            self.feedback = "Push smoothly back up to full arm extension."
            self.form_quality = "good"

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well, to_improve = super()._generate_coaching_notes(accuracy)
        if self.alignment_warnings > 5:
            to_improve.append("Keep your back and hips in a straight plank line throughout the set.")
        elif self.total > 0 and self.alignment_warnings == 0:
            did_well.append("Maintained steady torso alignment without hip sagging.")
        if self.asymmetry_warnings > 5:
            to_improve.append("Press evenly through both arms to avoid leaning to one side.")
        if self.shallow_attempts > 0:
            to_improve.append(
                f"Detected {self.shallow_attempts} partial descent(s) — bend elbows below 90° to complete full reps."
            )
        return did_well, to_improve


def process_pushup_video(file) -> dict:
    return run_video_analysis(
        file,
        "pushups",
        PushupAnalyzer(),
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )
