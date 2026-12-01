from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    get_visibility,
    run_video_analysis,
)


def _get_best_side(lm) -> tuple[int, int, int]:
    left_vis = (
        get_visibility(lm, PoseLandmark.LEFT_SHOULDER)
        + get_visibility(lm, PoseLandmark.LEFT_HIP)
        + get_visibility(lm, PoseLandmark.LEFT_ANKLE)
    )
    right_vis = (
        get_visibility(lm, PoseLandmark.RIGHT_SHOULDER)
        + get_visibility(lm, PoseLandmark.RIGHT_HIP)
        + get_visibility(lm, PoseLandmark.RIGHT_ANKLE)
    )
    if right_vis > left_vis:
        return int(PoseLandmark.RIGHT_SHOULDER), int(PoseLandmark.RIGHT_HIP), int(PoseLandmark.RIGHT_ANKLE)
    return int(PoseLandmark.LEFT_SHOULDER), int(PoseLandmark.LEFT_HIP), int(PoseLandmark.LEFT_ANKLE)


class SidePlankAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Side Plank"
    metric_type = "hold"

    def __init__(self):
        super().__init__()
        self.hip_drop_frames = 0

    def _analyze_landmarks(self, lm, dt: float) -> None:
        s, h, a = _get_best_side(lm)
        if get_visibility(lm, s) < 0.5 or get_visibility(lm, h) < 0.5 or get_visibility(lm, a) < 0.5:
            self.low_visibility_frames += 1
            self.status = "BAD VIEW"
            self.feedback = "Ensure your shoulder, hip, and ankle are clearly visible."
            self.form_quality = "medium"
            return

        shoulder = get_point(lm, s)
        hip = get_point(lm, h)
        ankle = get_point(lm, a)
        angle = calculate_angle(shoulder, hip, ankle)
        self.primary_angle = angle
        self.angles.append(angle)

        self.hold_seconds += dt
        hip_drop = lm[h].y - lm[s].y
        leg_flat = lm[h].y - lm[a].y

        if angle >= 165 and hip_drop < 0.05 and leg_flat < 0.07:
            self.good_frames += 1
            self.good_hold_seconds += dt
            self.status = "GOOD SIDE PLANK"
            self.feedback = "Good posture! Straight line from shoulders to ankles."
            self.form_quality = "good"
        elif angle >= 150 or hip_drop < 0.12:
            self.medium_frames += 1
            self.hip_drop_frames += 1
            self.status = "MEDIUM SIDE PLANK"
            self.feedback = "Lift your hips slightly to keep a straight side-plank line."
            self.form_quality = "medium"
        else:
            self.poor_frames += 1
            self.hip_drop_frames += 1
            self.status = "POOR SIDE PLANK"
            self.feedback = "Engage your obliques and push your hips up off the floor."
            self.form_quality = "poor"

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well, to_improve = super()._generate_coaching_notes(accuracy)
        if self.hip_drop_frames > 4:
            to_improve.append("Keep your hips stacked and lifted so your torso stays aligned with your legs.")
        return did_well, to_improve


def process_side_plank_video(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "side_plank",
        SidePlankAnalyzer(),
        resize_to=(960, 540),
    )
