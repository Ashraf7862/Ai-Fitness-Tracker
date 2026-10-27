import cv2
import mediapipe as mp
import numpy as np
import tempfile, os, subprocess, time
from collections import deque 

mp_pose = mp.solutions.pose
mp_draw = mp.solutions.drawing_utils


def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = abs(radians * 180 / np.pi)
    return 360 - angle if angle > 180 else angle


# ======================================================
# 📁 UPLOAD COBRA STRETCH (WORKING)
# ======================================================
def process_cobra_video(uploaded_file):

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

    cobra = correct = incorrect = 0
    display_pos = "REST"
    hold_frames = 0
    HOLD_THRESHOLD = int(fps * 2)

    spine_history = deque(maxlen=15)

    with mp_pose.Pose(min_detection_confidence=0.5,
                      min_tracking_confidence=0.5) as pose:

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb)
            image = frame.copy()

            if results.pose_landmarks:
                lm = results.pose_landmarks.landmark

                shoulder = [lm[11].x, lm[11].y]
                elbow = [lm[13].x, lm[13].y]
                wrist = [lm[15].x, lm[15].y]
                hip = [lm[23].x, lm[23].y]
                knee = [lm[25].x, lm[25].y]

                spine_angle = calculate_angle(shoulder, hip, knee)
                elbow_angle = calculate_angle(shoulder, elbow, wrist)

                spine_history.append(spine_angle)

                if spine_angle > 160:
                    display_pos = "REST"
                    hold_frames = 0

                elif spine_angle < 150:
                    display_pos = "COBRA"
                    hold_frames += 1

                    if hold_frames == HOLD_THRESHOLD:
                        cobra += 1
                        if elbow_angle > 150 and spine_angle < 140:
                            correct += 1
                        else:
                            incorrect += 1

                mp_draw.draw_landmarks(image, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)

            acc = (correct / cobra * 100) if cobra > 0 else 0

            cv2.putText(image, f"Reps: {cobra}", (30,40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
            cv2.putText(image, f"Correct: {correct}", (30,80),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
            cv2.putText(image, f"Incorrect: {incorrect}", (30,120),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
            cv2.putText(image, f"Acc: {acc:.1f}%", (30,160),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)

            out.write(image)

    cap.release()
    out.release()
    return output_path, cobra, correct, incorrect, acc, 0

# ======================================================
# 🎥 FIXED LIVE COBRA FOR STREAMLIT
# ======================================================
def live_cobra():

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        yield None
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    pose = mp_pose.Pose()

    total = correct = incorrect = 0
    angles = []

    LOWER = 130
    UPPER = 135
    DOWN_LIMIT = 160

    state = "DOWN"
    hold_start = None
    min_hold_angle = 999

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.resize(frame, (1280, 720))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        angle = None

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            shoulder = [lm[12].x, lm[12].y]
            hip      = [lm[24].x, lm[24].y]
            knee     = [lm[26].x, lm[26].y]

            angle = calculate_angle(shoulder, hip, knee)
            angles.append(angle)
            mp_draw.draw_landmarks(frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)

            if state == "DOWN":
                if angle < DOWN_LIMIT:
                    state = "UP"
                    hold_start = time.time()
                    min_hold_angle = angle

            elif state == "UP":
                min_hold_angle = min(min_hold_angle, angle)
                
                if angle > DOWN_LIMIT:
                    hold_time = time.time() - hold_start
                    if hold_time >= 1:
                        total += 1
                        if LOWER <= min_hold_angle <= UPPER:
                            correct += 1
                        else:
                            incorrect += 1
                    state = "DOWN"

        acc = (correct/total*100) if total else 0
        a = int(angle) if angle else 0

        cv2.putText(frame, f"Reps: {total}", (20,40), cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        cv2.putText(frame, f"Correct: {correct}", (20,80), cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        cv2.putText(frame, f"Incorrect: {incorrect}", (20,120), cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
        cv2.putText(frame, f"Acc: {acc:.1f}%", (20,160), cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2)
        cv2.putText(frame, f"Angle: {a}", (1100,40), cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),2)

        yield frame, total, correct, incorrect, acc, angles

    cap.release()
    cv2.destroyAllWindows()
