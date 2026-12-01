import math

from services.exercises.pose_utils import (
    BaseExerciseAnalyzer,
    PoseLandmark,
    get_point,
    landmarks_visible,
    run_video_analysis,
)


class SideBendsAnalyzer(BaseExerciseAnalyzer):
    exercise_name = "Standing Side Bends"
    metric_type = "reps"

    def __init__(self):
        super().__init__()
        self.state = "STANDING"
        self.has_left = False
        self.has_right = False
        self.left_good = False
        self.right_good = False

    def _analyze_landmarks(self, lm, dt: float) -> None:
        required = [
            int(PoseLandmark.LEFT_SHOULDER),
            int(PoseLandmark.RIGHT_SHOULDER),
            int(PoseLandmark.LEFT_HIP),
            int(PoseLandmark.RIGHT_HIP),
        ]
        if not landmarks_visible(lm, required, 0.35):
            self.low_visibility_frames += 1
            self.status = "LOW VISIBILITY"
            self.feedback = "Face the camera with shoulders and hips visible."
            self.form_quality = "medium"
            return

        ls = get_point(lm, PoseLandmark.LEFT_SHOULDER)
        rs = get_point(lm, PoseLandmark.RIGHT_SHOULDER)
        lh = get_point(lm, PoseLandmark.LEFT_HIP)
        rh = get_point(lm, PoseLandmark.RIGHT_HIP)

        mid_shoulder = [(ls[0] + rs[0]) / 2.0, (ls[1] + rs[1]) / 2.0]
        mid_hip = [(lh[0] + rh[0]) / 2.0, (lh[1] + rh[1]) / 2.0]
        angle = math.degrees(
            math.atan2(mid_shoulder[1] - mid_hip[1], mid_shoulder[0] - mid_hip[0])
        )
        self.primary_angle = abs(angle + 90.0)
        self.angles.append(self.primary_angle)

        if angle > -80:
            self.has_right = True
            if angle > -75:
                self.right_good = True
            self.state = "BENDING"
            self.status = "RIGHT BEND"
            self.feedback = (
                "Good side stretch! Return upright and bend left."
                if self.right_good
                else "Bend slightly further sideways without leaning forward."
            )
            self.form_quality = "good" if self.right_good else "medium"
        elif angle < -100:
            self.has_left = True
            if angle < -105:
                self.left_good = True
            self.state = "BENDING"
            self.status = "LEFT BEND"
            self.feedback = (
                "Good side stretch! Return upright and bend right."
                if self.left_good
                else "Bend slightly further sideways without leaning forward."
            )
            self.form_quality = "good" if self.left_good else "medium"
        elif -95 < angle < -85:
            if self.state != "STANDING" and self.has_left and self.has_right:
                self.total += 1
                if self.left_good and self.right_good:
                    self.correct += 1
                    self.feedback = "Rep completed! Balanced stretch on both sides."
                    self.form_quality = "good"
                else:
                    self.incorrect += 1
                    self.feedback = "Bend a little deeper on both sides for full range."
                    self.form_quality = "poor"
                self.has_left = self.has_right = False
                self.left_good = self.right_good = False
            elif self.has_left and not self.has_right:
                self.feedback = "Now bend smoothly to the other side."
                self.form_quality = "good"
            elif self.has_right and not self.has_left:
                self.feedback = "Now bend smoothly to the opposite side."
                self.form_quality = "good"
            else:
                self.feedback = "Good posture! Bend smoothly side to side."
                self.form_quality = "good"
            self.state = "STANDING"
            self.status = "STANDING"


def process_side_bends_video(uploaded_file) -> dict:
    return run_video_analysis(
        uploaded_file,
        "side_bends",
        SideBendsAnalyzer(),
        resize_to=(960, 540),
    )
