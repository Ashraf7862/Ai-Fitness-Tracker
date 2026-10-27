import cv2
import mediapipe as mp
import numpy as np
import tempfile, os, subprocess
import math

mp_pose = mp.solutions.pose
mp_draw = mp.solutions.drawing_utils

def get_point(lm, idx):
    return [lm[idx].x, lm[idx].y]

def get_angle(center, point):
    return math.degrees(math.atan2(point[1] - center[1], point[0] - center[0]))

def get_dist(p1, p2):
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

def process_arm_circles_video(uploaded_file):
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
    
    prev_r_angle = None
    accum_r_angle = 0
    
    pose = mp_pose.Pose()

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.resize(frame, (out_w, out_h))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            rs = get_point(lm, mp_pose.PoseLandmark.RIGHT_SHOULDER)
            rw = get_point(lm, mp_pose.PoseLandmark.RIGHT_WRIST)

            curr_r_angle = get_angle(rs, rw)
            dist = get_dist(rs, rw)

            if prev_r_angle is not None:
                delta = curr_r_angle - prev_r_angle
                # Handle angle wrap around mapping to [-180, 180]
                if delta > 180: delta -= 360
                elif delta < -180: delta += 360
                
                accum_r_angle += abs(delta)
                
                if accum_r_angle >= 360:
                    total += 1
                    if dist > 0.15:  # Good arm extension
                        correct += 1
                    else:
                        incorrect += 1
                    accum_r_angle -= 360

            prev_r_angle = curr_r_angle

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
    cv2.putText(summary, "ARM CIRCLES SUMMARY", (200,80), cv2.FONT_HERSHEY_SIMPLEX,1.1,(255,255,255),2)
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


def live_arm_circles():
    cap = cv2.VideoCapture(0)
    pose = mp_pose.Pose()

    total = correct = incorrect = 0
    prev_r_angle = None
    accum_r_angle = 0

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.resize(frame, (1280, 720))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            def P(i): return [lm[i].x, lm[i].y]

            rs = P(mp_pose.PoseLandmark.RIGHT_SHOULDER)
            rw = P(mp_pose.PoseLandmark.RIGHT_WRIST)

            curr_r_angle = get_angle(rs, rw)
            dist = get_dist(rs, rw)

            if prev_r_angle is not None:
                delta = curr_r_angle - prev_r_angle
                if delta > 180: delta -= 360
                elif delta < -180: delta += 360
                
                accum_r_angle += abs(delta)
                
                if accum_r_angle >= 360:
                    total += 1
                    if dist > 0.15:
                        correct += 1
                    else:
                        incorrect += 1
                    accum_r_angle -= 360

            prev_r_angle = curr_r_angle
            mp_draw.draw_landmarks(frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        acc = (correct/total*100) if total else 0
        cv2.putText(frame, f"Total: {total}", (20,40), cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        cv2.putText(frame, f"Correct: {correct}", (20,90), cv2.FONT_HERSHEY_SIMPLEX,1,(0,200,0),2)
        cv2.putText(frame, f"Incorrect: {incorrect}", (20,140), cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
        cv2.putText(frame, f"Acc: {acc:.1f}%", (20,190), cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2)

        yield frame, total, correct, incorrect, acc, []

    cap.release()
