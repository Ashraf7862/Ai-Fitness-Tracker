import cv2
import mediapipe as mp
import numpy as np
import tempfile, os, subprocess

mp_pose = mp.solutions.pose
mp_draw = mp.solutions.drawing_utils

def get_point(lm, idx):
    return [lm[idx].x, lm[idx].y]

def process_standing_march(uploaded_file):
    temp = tempfile.mkdtemp()
    input_path = os.path.join(temp, "input.mp4")
    avi_path   = os.path.join(temp, "processed.avi")
    final_mp4  = os.path.join(temp, "final_output.mp4")

    with open(input_path, "wb") as f:
        f.write(uploaded_file.read())

    cap = cv2.VideoCapture(input_path)
    fps = int(cap.get(cv2.CAP_PROP_FPS)) or 25
    out_w, out_h = 960, 540
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(avi_path, fourcc, fps, (out_w, out_h))

    total = correct = incorrect = 0
    state = "DOWN"
    has_left = False
    has_right = False
    left_good = False
    right_good = False

    pose = mp_pose.Pose()

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.resize(frame, (out_w, out_h))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            lh = get_point(lm, mp_pose.PoseLandmark.LEFT_HIP)
            rh = get_point(lm, mp_pose.PoseLandmark.RIGHT_HIP)
            lk = get_point(lm, mp_pose.PoseLandmark.LEFT_KNEE)
            rk = get_point(lm, mp_pose.PoseLandmark.RIGHT_KNEE)

            # Knee is "up" if its y is close to or above the hip y.
            # In mediapipe, y goes top to bottom.
            left_up = lk[1] < lh[1] + 0.1
            right_up = rk[1] < rh[1] + 0.1
            
            # Form is considered good if knee comes fully above hip
            left_high = lk[1] < lh[1] + 0.05
            right_high = rk[1] < rh[1] + 0.05

            if left_up:
                has_left = True
                if left_high: left_good = True
            
            if right_up:
                has_right = True
                if right_high: right_good = True

            # Reset logic: both feet roughly same height, lower down
            if not left_up and not right_up:
                if state == "UP" or (has_left and has_right):
                    # Complete rep when we return down and have lifted both legs
                    if has_left and has_right:
                        total += 1
                        if left_good and right_good:
                            correct += 1
                        else:
                            incorrect += 1
                        # Reset
                        has_left = False
                        has_right = False
                        left_good = False
                        right_good = False
                state = "DOWN"
            else:
                state = "UP"

            mp_draw.draw_landmarks(frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        acc = (correct/total*100) if total else 0
        cv2.putText(frame, f"Total: {total}", (20,60), cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        cv2.putText(frame, f"Correct: {correct}", (20,110), cv2.FONT_HERSHEY_SIMPLEX,1,(0,200,0),2)
        cv2.putText(frame, f"Incorrect: {incorrect}", (20,160), cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
        cv2.putText(frame, f"Accuracy: {acc:.1f}%", (20,210), cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2)

        out.write(frame)

    cap.release()
    out.release()

    # summary frame
    summary = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    cv2.putText(summary, "STANDING MARCH SUMMARY", (200,80), cv2.FONT_HERSHEY_SIMPLEX,1.1,(255,255,255),2)
    cv2.putText(summary, f"Total: {total}", (200,160), cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
    cv2.putText(summary, f"Correct: {correct}", (200,200), cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
    cv2.putText(summary, f"Incorrect: {incorrect}", (200,240), cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
    cv2.putText(summary, f"Accuracy: {acc:.1f}%", (200,280), cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2)

    cap2 = cv2.VideoCapture(avi_path)
    out2 = cv2.VideoWriter(avi_path.replace(".avi","_final.avi"), fourcc, fps, (out_w, out_h))
    while True:
        ret, fr = cap2.read()
        if not ret: break
        out2.write(fr)
    out2.write(summary)
    cap2.release()
    out2.release()

    final_input = avi_path.replace(".avi","_final.avi")
    subprocess.run(["ffmpeg","-y","-i",final_input,"-c:v","libx264","-pix_fmt","yuv420p","-preset","fast",final_mp4],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return final_mp4, total, correct, incorrect, acc, 0


def live_standing_march():
    cap = cv2.VideoCapture(0)
    pose = mp_pose.Pose()

    total = correct = incorrect = 0
    state = "DOWN"
    has_left = False
    has_right = False
    left_good = False
    right_good = False

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.resize(frame, (1280, 720))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            def P(i): return lm[i].x, lm[i].y

            lh = P(mp_pose.PoseLandmark.LEFT_HIP)
            rh = P(mp_pose.PoseLandmark.RIGHT_HIP)
            lk = P(mp_pose.PoseLandmark.LEFT_KNEE)
            rk = P(mp_pose.PoseLandmark.RIGHT_KNEE)

            left_up = lk[1] < lh[1] + 0.1
            right_up = rk[1] < rh[1] + 0.1
            
            left_high = lk[1] < lh[1] + 0.05
            right_high = rk[1] < rh[1] + 0.05

            if left_up:
                has_left = True
                if left_high: left_good = True
            
            if right_up:
                has_right = True
                if right_high: right_good = True

            if not left_up and not right_up:
                if state == "UP" or (has_left and has_right):
                    if has_left and has_right:
                        total += 1
                        if left_good and right_good:
                            correct += 1
                        else:
                            incorrect += 1
                        has_left = False
                        has_right = False
                        left_good = False
                        right_good = False
                state = "DOWN"
            else:
                state = "UP"

            mp_draw.draw_landmarks(frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        acc = (correct/total*100) if total else 0
        cv2.putText(frame, f"Total: {total}", (20,40), cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        cv2.putText(frame, f"Correct: {correct}", (20,90), cv2.FONT_HERSHEY_SIMPLEX,1,(0,200,0),2)
        cv2.putText(frame, f"Incorrect: {incorrect}", (20,140), cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
        cv2.putText(frame, f"Acc: {acc:.1f}%", (20,190), cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2)
        cv2.putText(frame, f"State: {state}", (20,240), cv2.FONT_HERSHEY_SIMPLEX,1,(255,0,255),2)

        yield frame, total, correct, incorrect, acc, []

    cap.release()
