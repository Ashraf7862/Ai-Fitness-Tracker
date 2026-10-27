import cv2
import mediapipe as mp
import numpy as np
import tempfile, os

mp_pose = mp.solutions.pose
mp_draw = mp.solutions.drawing_utils


# ======================================================
# 📐 ANGLE CALCULATION
# ======================================================
def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - \
              np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = abs(radians * 180 / np.pi)
    return 360-angle if angle > 180 else angle


# ======================================================
# ⚙️ CRUNCH THRESHOLDS (TUNED)
# ======================================================
UP_THRESHOLD = 145        # must cross this to be a crunch attempt
DOWN_THRESHOLD = 155      # must return here to end rep
GOOD_DEPTH = 135          # below this = correct crunch


# ======================================================
# 📁 UPLOAD CRUNCH VIDEO
# ======================================================
def process_crunch_video(uploaded_file):

    temp = tempfile.mkdtemp()
    input_path = os.path.join(temp, "input.mp4")
    output_path = os.path.join(temp, "output.mp4")

    with open(input_path, "wb") as f:
        f.write(uploaded_file.read())

    cap = cv2.VideoCapture(input_path)
    width, height = int(cap.get(3)), int(cap.get(4))
    fps = int(cap.get(5)) or 25

    out = cv2.VideoWriter(
        output_path,
        cv2.VideoWriter_fourcc(*"avc1"),
        fps,
        (width, height)
    )

    total = correct = incorrect = 0
    state = "DOWN"
    rep_started = False
    min_angle = 999

    with mp_pose.Pose(min_detection_confidence=0.5,
                      min_tracking_confidence=0.5) as pose:

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = pose.process(rgb)
            image = frame.copy()

            angle = None

            if res.pose_landmarks:
                lm = res.pose_landmarks.landmark

                ear      = [lm[8].x,  lm[8].y]
                shoulder = [lm[12].x, lm[12].y]
                hip      = [lm[24].x, lm[24].y]

                angle = calculate_angle(ear, shoulder, hip)

                # ---------------- STATE MACHINE ----------------
                if state == "DOWN":
                    if angle < UP_THRESHOLD:
                        state = "UP"
                        rep_started = True
                        min_angle = angle

                elif state == "UP":
                    min_angle = min(min_angle, angle)

                    if angle > DOWN_THRESHOLD:
                        if rep_started:
                            total += 1
                            if min_angle < GOOD_DEPTH:
                                correct += 1
                            else:
                                incorrect += 1
                        # reset for next cycle
                        state = "DOWN"
                        rep_started = False
                        min_angle = 999

                mp_draw.draw_landmarks(
                    image, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)

            acc = (correct / total * 100) if total else 0

            # 📊 STATS
            cv2.putText(image, f"Reps: {total}", (30,40),
                        cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
            cv2.putText(image, f"Correct: {correct}", (30,80),
                        cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
            cv2.putText(image, f"Incorrect: {incorrect}", (30,120),
                        cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
            cv2.putText(image, f"Acc: {acc:.1f}%", (30,160),
                        cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2)

            if angle is not None:
                cv2.putText(image, f"Angle: {int(angle)}",
                            (width-300,40),
                            cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),2)

            out.write(image)

    cap.release()
    out.release()

    return output_path, total, correct, incorrect, acc, 0


# ======================================================
# 🎥 LIVE CRUNCH COUNTER (SAME LOGIC)
# ======================================================
def live_crunch_counter_annotated():

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        yield None
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    pose = mp_pose.Pose()

    total = correct = incorrect = 0
    state = "DOWN"
    rep_started = False
    min_angle = 999

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.resize(frame, (1280,720))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        angle = None

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark

            ear      = [lm[8].x,  lm[8].y]
            shoulder = [lm[12].x, lm[12].y]
            hip      = [lm[24].x, lm[24].y]

            angle = calculate_angle(ear, shoulder, hip)

            if state == "DOWN":
                if angle < UP_THRESHOLD:
                    state = "UP"
                    rep_started = True
                    min_angle = angle

            elif state == "UP":
                min_angle = min(min_angle, angle)

                if angle > DOWN_THRESHOLD:
                    if rep_started:
                        total += 1
                        if min_angle < GOOD_DEPTH:
                            correct += 1
                        else:
                            incorrect += 1
                    state = "DOWN"
                    rep_started = False
                    min_angle = 999

            mp_draw.draw_landmarks(
                frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        acc = (correct/total*100) if total else 0

        cv2.putText(frame, f"Reps: {total}", (20,40),
                    cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        cv2.putText(frame, f"Correct: {correct}", (20,80),
                    cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        cv2.putText(frame, f"Incorrect: {incorrect}", (20,120),
                    cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
        cv2.putText(frame, f"Acc: {acc:.1f}%", (20,160),
                    cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2)

        if angle is not None:
            cv2.putText(frame, f"Angle: {int(angle)}",
                        (980,40),
                        cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),2)

        yield frame, total, correct, incorrect, acc, []

    cap.release()
    cv2.destroyAllWindows()
