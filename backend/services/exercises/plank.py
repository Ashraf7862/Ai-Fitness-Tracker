import cv2
import mediapipe as mp
import numpy as np
import tempfile
import os
import streamlit as st

mp_pose = mp.solutions.pose
mp_draw = mp.solutions.drawing_utils


# =====================================================
# 📐 ANGLE CALCULATION
# =====================================================
def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - \
              np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = abs(radians * 180 / np.pi)
    return 360-angle if angle > 180 else angle


# =====================================================
# 🔁 AUTO SIDE SELECTION (LEFT / RIGHT)
# =====================================================
def get_best_side(lm):
    left_vis  = lm[11].visibility + lm[23].visibility
    right_vis = lm[12].visibility + lm[24].visibility

    if right_vis > left_vis:
        return 12, 24, 28   # right shoulder, hip, ankle
    return 11, 23, 27       # left shoulder, hip, ankle


# =====================================================
# ================= UPLOAD MODE ======================
# =====================================================
def process_plank_video(uploaded_file):

    temp = tempfile.mkdtemp()
    input_path = os.path.join(temp, "input.mp4")
    output_path = os.path.join(temp, "output.mp4")

    with open(input_path, "wb") as f:
        f.write(uploaded_file.read())

    cap = cv2.VideoCapture(input_path)
    fps = int(cap.get(cv2.CAP_PROP_FPS)) or 25

    out_w, out_h = 1280, 720
    out = cv2.VideoWriter(
        output_path,
        cv2.VideoWriter_fourcc(*"avc1"),
        fps,
        (out_w, out_h)
    )

    good = medium = poor = 0
    pose = mp_pose.Pose(min_detection_confidence=0.5,
                        min_tracking_confidence=0.5)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)
        img = cv2.resize(frame, (out_w, out_h))

        feedback = "NO PERSON"
        color = (255, 255, 255)
        angle = 0

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            s, h, a = get_best_side(lm)

            if lm[s].visibility > 0.5 and lm[h].visibility > 0.5:
                shoulder = [lm[s].x, lm[s].y]
                hip      = [lm[h].x, lm[h].y]
                ankle    = [lm[a].x, lm[a].y]

                angle = calculate_angle(shoulder, hip, ankle)

                # 🔥 MAIN PLANK LOGIC (HUMAN-LIKE)
                hip_offset = abs(lm[h].y - lm[s].y)

                if hip_offset < 0.05:
                    feedback = "GOOD PLANK"
                    color = (0, 255, 0)
                    good += 1
                elif hip_offset < 0.10:
                    feedback = "MEDIUM PLANK"
                    color = (0, 255, 255)
                    medium += 1
                else:
                    feedback = "POOR PLANK"
                    color = (0, 0, 255)
                    poor += 1

                mp_draw.draw_landmarks(
                    img, res.pose_landmarks, mp_pose.POSE_CONNECTIONS
                )

        cv2.putText(img, feedback, (40, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.4, color, 3)
        cv2.putText(img, f"Angle: {int(angle)}", (1050, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 2)

        out.write(img)

    cap.release()
    out.release()
    cv2.destroyAllWindows()

    total = max(1, good + medium + poor)
    accuracy = (good / total) * 100

    return output_path, total, good, poor, accuracy, 0


# =====================================================
# ================= LIVE MODE =========================
# =====================================================
def live_plank():

    pose = mp_pose.Pose(min_detection_confidence=0.5,
                        min_tracking_confidence=0.5)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.error("🚨 Camera not detected!")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    good = medium = poor = 0
    angles = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)
        img = cv2.resize(frame, (1280, 720))

        feedback = "NO PERSON"
        color = (255, 255, 255)
        angle = 0

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            s, h, a = get_best_side(lm)

            if lm[s].visibility > 0.5 and lm[h].visibility > 0.5:
                shoulder = [lm[s].x, lm[s].y]
                hip      = [lm[h].x, lm[h].y]
                ankle    = [lm[a].x, lm[a].y]

                angle = calculate_angle(shoulder, hip, ankle)
                angles.append(angle)

                hip_offset = abs(lm[h].y - lm[s].y)

                if hip_offset < 0.05:
                    feedback = "GOOD PLANK"
                    color = (0,255,0)
                    good += 1
                elif hip_offset < 0.10:
                    feedback = "MEDIUM PLANK"
                    color = (0,255,255)
                    medium += 1
                else:
                    feedback = "POOR PLANK"
                    color = (0,0,255)
                    poor += 1

                mp_draw.draw_landmarks(
                    img, res.pose_landmarks, mp_pose.POSE_CONNECTIONS
                )

        total = max(1, good + medium + poor)
        accuracy = (good / total) * 100

        cv2.putText(img, feedback, (40, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.3, color, 3)
        cv2.putText(img, f"GOOD: {good}", (40, 140),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
        cv2.putText(img, f"MEDIUM: {medium}", (40, 190),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 2)
        cv2.putText(img, f"POOR: {poor}", (40, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
        cv2.putText(img, f"Acc: {accuracy:.1f}%", (40, 290),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)
        cv2.putText(img, f"Angle: {int(angle)}", (1050, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 2)

        yield img, total, good, poor, accuracy, angles

    cap.release()
    cv2.destroyAllWindows()
