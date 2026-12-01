from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    get_visibility,
    run_video_analysis,
)


def _get_best_side(lm) -> tuple[int, int, int, int, int]:
    left_vis = get_visibility(lm, PoseLandmark.LEFT_SHOULDER) + get_visibility(lm, PoseLandmark.LEFT_HIP)
    right_vis = get_visibility(lm, PoseLandmark.RIGHT_SHOULDER) + get_visibility(lm, PoseLandmark.RIGHT_HIP)
    if right_vis > left_vis:
        return (
            int(PoseLandmark.RIGHT_SHOULDER),
            int(PoseLandmark.RIGHT_ELBOW),
            int(PoseLandmark.RIGHT_WRIST),
            int(PoseLandmark.RIGHT_HIP),
            int(PoseLandmark.RIGHT_KNEE),
        )
    return (
        int(PoseLandmark.LEFT_SHOULDER),
        int(PoseLandmark.LEFT_ELBOW),
        int(PoseLandmark.LEFT_WRIST),
        int(PoseLandmark.LEFT_HIP),
        int(PoseLandmark.LEFT_KNEE),
    )


class CobraAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Cobra Stretch"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.hold_elapsed = 0.0
        self.counted_this_hold = False

    def _analyze_landmarks(self, lm, dt: float) -> None:
        s, e, w, h, k = _get_best_side(lm)
        shoulder = get_point(lm, s)
        elbow = get_point(lm, e)
        wrist = get_point(lm, w)
        hip = get_point(lm, h)
        knee = get_point(lm, k)

        spine_angle = calculate_angle(shoulder, hip, knee)
        elbow_angle = calculate_angle(shoulder, elbow, wrist)
        self.primary_angle = spine_angle
        self.angles.append(spine_angle)

        if spine_angle > 160:
            self.status = "REST"
            self.hold_elapsed = 0.0
            self.counted_this_hold = False
            self.feedback = "Press through your hands to lift your chest into cobra stretch."
            self.form_quality = "neutral"
        elif spine_angle < 150:
            self.status = "COBRA"
            self.hold_seconds += dt
            self.hold_elapsed += dt
            if not self.counted_this_hold and self.hold_elapsed >= 2.0:
                self.total += 1
                self.counted_this_hold = True
                if elbow_angle > 150 and spine_angle < 140:
                    self.correct += 1
                    self.feedback = "Rep completed! Good cobra stretch and chest lift."
                    self.form_quality = "good"
                else:
                    self.incorrect += 1
                    self.feedback = "Extend your elbows more while keeping pelvis grounded."
                    self.form_quality = "poor"
            elif self.counted_this_hold:
                self.feedback = "Hold complete — lower slowly back to rest."
                self.form_quality = "good"
            else:
                remaining = max(0.0, 2.0 - self.hold_elapsed)
                self.feedback = f"Good stretch! Hold steady for {remaining:.1f}s more."
                self.form_quality = "good" if elbow_angle > 150 else "medium"
        else:
            self.status = "TRANSITION"
            self.feedback = "Lift your chest slightly higher for a full stretch."
            self.form_quality = "medium"


def process_cobra_video(uploaded_file) -> dict:
    return run_video_analysis(uploaded_file, "cobra_stretch", CobraAnalyzer())
