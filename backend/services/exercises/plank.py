from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    calculate_angle,
    get_point,
    get_visibility,
    run_video_analysis,
)


def get_best_side(lm) -> tuple[int, int, int]:
    left_vis = get_visibility(lm, PoseLandmark.LEFT_SHOULDER) + get_visibility(lm, PoseLandmark.LEFT_HIP)
    right_vis = get_visibility(lm, PoseLandmark.RIGHT_SHOULDER) + get_visibility(lm, PoseLandmark.RIGHT_HIP)
    if right_vis > left_vis:
        return int(PoseLandmark.RIGHT_SHOULDER), int(PoseLandmark.RIGHT_HIP), int(PoseLandmark.RIGHT_ANKLE)
    return int(PoseLandmark.LEFT_SHOULDER), int(PoseLandmark.LEFT_HIP), int(PoseLandmark.LEFT_ANKLE)


class PlankAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Plank"
    metric_type = "hold"

    def __init__(self):
        super().__init__()
        self.sag_frames = 0
        self.pike_frames = 0

    def _analyze_landmarks(self, lm, dt: float) -> None:
        s, h, a = get_best_side(lm)
        if get_visibility(lm, s) <= 0.5 or get_visibility(lm, h) <= 0.5:
            self.low_visibility_frames += 1
            self.status = "ADJUST VIEW"
            self.feedback = "Position your side profile so shoulders and hips are visible."
            self.form_quality = "medium"
            return

        shoulder = get_point(lm, s)
        hip = get_point(lm, h)
        ankle = get_point(lm, a)
        angle = calculate_angle(shoulder, hip, ankle)
        self.primary_angle = angle
        self.angles.append(angle)

        self.hold_seconds += dt
        hip_diff = lm[h].y - lm[s].y
        hip_offset = abs(hip_diff)

        if hip_offset < 0.05:
            self.good_frames += 1
            self.good_hold_seconds += dt
            self.status = "GOOD PLANK"
            self.feedback = "Good posture! Keep your core tight and body straight."
            self.form_quality = "good"
        elif hip_offset < 0.10:
            self.medium_frames += 1
            self.status = "MEDIUM PLANK"
            if hip_diff > 0:
                self.sag_frames += 1
                self.feedback = "Keep your back straight — lift your hips slightly."
            else:
                self.pike_frames += 1
                self.feedback = "Lower your hips slightly to stay level with your shoulders."
            self.form_quality = "medium"
        else:
            self.poor_frames += 1
            self.status = "POOR PLANK"
            if hip_diff > 0:
                self.sag_frames += 1
                self.feedback = "Hips are sagging — brace your abs and raise your hips."
            else:
                self.pike_frames += 1
                self.feedback = "Hips are too high — lower into a flat plank line."
            self.form_quality = "poor"

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well, to_improve = super()._generate_coaching_notes(accuracy)
        if self.sag_frames > self.pike_frames and self.sag_frames > 3:
            to_improve.append("Avoid letting your lower back sag — squeeze your core and glutes.")
        elif self.pike_frames > self.sag_frames and self.pike_frames > 3:
            to_improve.append("Avoid raising your hips above shoulder height.")
        return did_well, to_improve


def process_plank_video(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "plank",
        PlankAnalyzer(),
        resize_to=(1280, 720),
    )
