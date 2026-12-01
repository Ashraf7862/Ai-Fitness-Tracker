import math

from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    get_point,
    get_visibility,
    run_video_analysis,
)


def _get_angle(center, point) -> float:
    return math.degrees(math.atan2(point[1] - center[1], point[0] - center[0]))


def _get_dist(p1, p2) -> float:
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


class ArmCirclesAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Arm Circles"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.prev_angle = None
        self.accum_angle = 0.0
        self.short_reach_reps = 0

    def _analyze_landmarks(self, lm, dt: float) -> None:
        right_vis = get_visibility(lm, PoseLandmark.RIGHT_SHOULDER) + get_visibility(
            lm, PoseLandmark.RIGHT_WRIST
        )
        left_vis = get_visibility(lm, PoseLandmark.LEFT_SHOULDER) + get_visibility(
            lm, PoseLandmark.LEFT_WRIST
        )
        if max(right_vis, left_vis) < 0.8:
            self.low_visibility_frames += 1
            self.status = "LOW VISIBILITY"
            self.feedback = "Face the camera with both arms clearly visible."
            self.form_quality = "medium"
            return

        if right_vis >= left_vis:
            shoulder = get_point(lm, PoseLandmark.RIGHT_SHOULDER)
            wrist = get_point(lm, PoseLandmark.RIGHT_WRIST)
        else:
            shoulder = get_point(lm, PoseLandmark.LEFT_SHOULDER)
            wrist = get_point(lm, PoseLandmark.LEFT_WRIST)

        curr_angle = _get_angle(shoulder, wrist)
        dist = _get_dist(shoulder, wrist)
        self.primary_angle = abs(curr_angle)

        if self.prev_angle is not None:
            delta = curr_angle - self.prev_angle
            if delta > 180:
                delta -= 360
            elif delta < -180:
                delta += 360

            self.accum_angle += abs(delta)
            if self.accum_angle >= 360:
                self.total += 1
                self.accum_angle -= 360
                self.status = "CIRCLE COMPLETE"
                if dist > 0.15:
                    self.correct += 1
                    self.feedback = "Rep completed! Good full arm extension."
                    self.form_quality = "good"
                else:
                    self.incorrect += 1
                    self.short_reach_reps += 1
                    self.feedback = "Extend your arms fully out from your shoulders."
                    self.form_quality = "poor"
                self.prev_angle = curr_angle
                return

            if dist <= 0.15:
                self.status = "CIRCLING"
                self.feedback = "Extend your arms fully while rotating."
                self.form_quality = "medium"
            elif abs(delta) > 3.0:
                self.status = "CIRCLING"
                self.feedback = "Movement detected correctly — keep smooth circles."
                self.form_quality = "good"
            else:
                self.status = "READY"
                self.feedback = "Extend your arms out and make controlled circles."
                self.form_quality = "good"
        else:
            self.status = "READY"
            self.feedback = "Extend your arms fully and start rotating."
            self.form_quality = "good"

        self.prev_angle = curr_angle

    def _generate_coaching_notes(self, accuracy: float) -> tuple[list[str], list[str]]:
        did_well, to_improve = super()._generate_coaching_notes(accuracy)
        if self.short_reach_reps > 0:
            to_improve.append("Keep your elbows straight and reach wider during each arm circle.")
        return did_well, to_improve


def process_arm_circles_video(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "arm_circles",
        ArmCirclesAnalyzer(),
        resize_to=(960, 540),
    )
