import streamlit as st
import time
from datetime import datetime
import os
from ai_feedback import get_ai_feedback
from database import SessionLocal
from models import WorkoutSession

from jumping_jacks import process_jumping_jacks, live_jumping_jacks
from cobra import process_cobra_video, live_cobra
from side_plank import process_side_plank_video, live_side_plank
from plank import process_plank_video, live_plank
from gym_code import process_squat_video, run_squat_live
from mountain_climber import process_mountain_video, live_mountain
from pushups import process_pushup_video, run_pushup_live

from standing_march import process_standing_march, live_standing_march
from lunges import process_lunges_video, live_lunges
from arm_circles import process_arm_circles_video, live_arm_circles
from side_bends import process_side_bends_video, live_side_bends

EXERCISE_INFO = {
    "Jumping Jacks": {
        "video": "jj_1.mp4",
        "target": "Full Body, Cardio",
        "instructions": "- Stand upright with your legs together, arms at your sides.\n- Bend your knees slightly, and jump into the air.\n- As you jump, spread your legs to be about shoulder-width apart and stretch your arms out and over your head.\n- Jump back to starting position.",
        "mistakes": "Landing too heavy on your feet, not fully extending arms, bad posture.",
        "safety": "Wear supportive shoes, ensure clear space around you."
    },
    "Cobra Stretch": {
        "video": "cobra.mp4",
        "target": "Lower Back, Core, Flexibility",
        "instructions": "- Lie flat on your stomach with your legs straight and feet together.\n- Place your hands under your shoulders.\n- Push up your upper body, keeping your pelvis on the floor.\n- Hold the position, then slowly lower yourself.",
        "mistakes": "Pushing too far back causing sharp pain, shrugging shoulders.",
        "safety": "Keep neck neutral, do not stress lower back excessively."
    },
    "Side Plank": {
        "video": "s_plank_1.mp4",
        "target": "Obliques, Core",
        "instructions": "- Lie on your side with your legs straight.\n- Prop your body up on your elbow, keeping your body in a straight line.\n- Hold the position for the required time.",
        "mistakes": "Letting hips sag, leaning too far forward or backward.",
        "safety": "If too difficult, perform the plank from your knees."
    },
    "Plank": {
        "video": "flat_plank_1.mp4",
        "target": "Core, Shoulders",
        "instructions": "- Start in a push-up position, but with weight on your forearms instead of hands.\n- Keep your body in a straight line from head to heels.\n- Engage your core and hold.",
        "mistakes": "Letting lower back sag, raising hips too high, neck not neutral.",
        "safety": "Ensure elbows are directly under shoulders to avoid joint stress."
    },
    "Squats": {
        "video": "squats.mp4",
        "target": "Quads, Glutes, Hamstrings",
        "instructions": "- Stand with feet shoulder-width apart.\n- Lower your hips back and down as if sitting in a chair.\n- Keep your chest up and back straight.\n- Push through your heels to return to standing.",
        "mistakes": "Knees caving inwards, heels lifting off the floor, rounding lower back.",
        "safety": "Don't extend knees past your toes, engage core."
    },
    "Mountain Climbers": {
        "video": "mc.mp4",
        "target": "Core, Shoulders, Cardio",
        "instructions": "- Start in a high plank position.\n- Bring one knee towards your chest, then quickly switch legs.\n- Keep a fast, alternating pace while maintaining a strong plank.",
        "mistakes": "Bouncing hips, rounding back, looking down instead of slightly forward.",
        "safety": "Keep your core tight to protect your lower back."
    },
    "Push-ups": {
        "video": "pushups.mp4",
        "target": "Chest, Triceps, Shoulders",
        "instructions": "- Start in a high plank position with hands slightly wider than shoulders.\n- Lower your body until your chest nearly touches the floor.\n- Push back up rapidly to starting position.",
        "mistakes": "Flaring elbows out too much, sagging hips, dropping head.",
        "safety": "Keep a straight line from head to heels."
    },
    "Standing March": {
        "video": "standing_march.mp4",
        "target": "Cardio, Core, Legs",
        "instructions": "- Stand tall with feet shoulder-width apart.\n- Lift your left knee up towards your chest, then lower it.\n- Lift your right knee up towards your chest, then lower it.\n- Alternate legs continuously.",
        "mistakes": "Leaning back too far, not lifting knees high enough.",
        "safety": "Engage your core to maintain balance."
    },
    "Lunges": {
        "video": "lunges.mp4",
        "target": "Quads, Glutes, Hamstrings",
        "instructions": "- Stand tall.\n- Step forward with one leg and lower your hips until both knees are bent at a 90-degree angle.\n- Push back up to the starting position.",
        "mistakes": "Letting the front knee go past the toes, dropping the chest.",
        "safety": "Keep your upper body straight and core engaged."
    },
    "Arm Circles": {
        "video": "arm_circles.mp4",
        "target": "Shoulders, Arms",
        "instructions": "- Stand with feet shoulder-width apart.\n- Extend arms straight out to the sides.\n- Slowly make circular motions with your arms.",
        "mistakes": "Using momentum instead of controlled movement, bending elbows.",
        "safety": "Start with small circles to warm up the joints."
    },
    "Standing Side Bends": {
        "video": "side_bends.mp4",
        "target": "Obliques, Core",
        "instructions": "- Stand with feet shoulder-width apart.\n- Slowly bend your torso to the right side.\n- Return to the center, then bend to the left side.",
        "mistakes": "Bending forward or backward instead of purely sideways.",
        "safety": "Do not overstretch; only bend as far as comfortable."
    }
}

def save_session(user_id, exercise, duration, total, correct, incorrect, acc, date, start_time, end_time):
    db = SessionLocal()
    try:
        session = WorkoutSession(
            user_id=user_id,
            exercise_name=exercise,
            duration_minutes=duration,
            total_reps=total,
            correct_reps=correct,
            incorrect_reps=incorrect,
            accuracy=acc,
            date=date,
            start_time=start_time,
            end_time=end_time
        )
        db.add(session)
        db.commit()
    except Exception as e:
        db.rollback()
        st.error(f"Failed to save session: {e}")
    finally:
        db.close()

def render_exercise_view(user_id: int, mode="free", exercise_name=None, target_reps=None, target_duration=None):
    if mode == "free":
        st.markdown("<h2 class='title-ultra'>Workout Center</h2>", unsafe_allow_html=True)
        
        default_index = 0
        if "selected_exercise_free" in st.session_state and st.session_state.selected_exercise_free in EXERCISE_INFO:
            default_index = list(EXERCISE_INFO.keys()).index(st.session_state.selected_exercise_free)
            
        exercise = st.selectbox(
            "Choose Exercise",
            list(EXERCISE_INFO.keys()),
            index=default_index
        )
    else:
        exercise = exercise_name
        st.info(f"🎯 Target: {target_reps if target_reps else target_duration} {'Reps' if target_reps else 'Seconds'}")

    
    info = EXERCISE_INFO[exercise]
    
    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown(f"### 🎥 {exercise} Demo")
        if os.path.exists(info["video"]):
            st.video(info["video"])
        else:
            st.warning("Demo video currently unavailable.")
            
    with col2:
        st.markdown("### 📖 How to Perform This Exercise")
        st.markdown(f"**Target Muscles:** {info['target']}")
        st.markdown("**Instructions:**")
        st.markdown(info["instructions"])
        st.markdown("**Common Mistakes:**")
        st.markdown(info["mistakes"])
        st.markdown("**Safety Tips:**")
        st.info(info["safety"])
        
    st.markdown("---")
    
    mode = st.radio("Workout Mode", ["Live Camera", "Upload Video"])
    
    if mode == "Upload Video":
        st.subheader(f"📤 Upload {exercise} Video")
        file = st.file_uploader(f"Upload {exercise} video", type=["mp4","avi"])

        if st.button("🚀 Process Video"):
            if not file:
                st.warning("⚠ Please upload a video first.")
            else:
                start_dt = datetime.now()
                with st.spinner("⏳ Processing..."):
                    if exercise == "Jumping Jacks":
                        video_path, total, correct, incorrect, acc, avg_angle = process_jumping_jacks(file)
                    elif exercise == "Cobra Stretch":
                        video_path, total, correct, incorrect, acc, avg_angle = process_cobra_video(file)
                    elif exercise == "Side Plank":
                        video_path, total, correct, incorrect, acc, avg_angle = process_side_plank_video(file)
                    elif exercise == "Plank":
                        video_path, total, correct, incorrect, acc, avg_angle = process_plank_video(file)
                    elif exercise == "Squats":
                        video_path, total, correct, incorrect, acc, avg_angle = process_squat_video(file)
                    elif exercise == "Mountain Climbers":
                        video_path, total, correct, incorrect, acc, avg_angle = process_mountain_video(file)
                    elif exercise == "Push-ups":
                        video_path, total, correct, incorrect, acc, avg_angle = process_pushup_video(file)
                    elif exercise == "Standing March":
                        video_path, total, correct, incorrect, acc, avg_angle = process_standing_march(file)
                    elif exercise == "Lunges":
                        video_path, total, correct, incorrect, acc, avg_angle = process_lunges_video(file)
                    elif exercise == "Arm Circles":
                        video_path, total, correct, incorrect, acc, avg_angle = process_arm_circles_video(file)
                    elif exercise == "Standing Side Bends":
                        video_path, total, correct, incorrect, acc, avg_angle = process_side_bends_video(file)

                end_dt = datetime.now()
                duration = max(0.1, (end_dt - start_dt).total_seconds() / 60.0)
                
                # Save to db
                save_session(user_id, exercise, duration, total, correct, incorrect, acc, start_dt.date(), start_dt.time(), end_dt.time())
                
                st.success("🎉 Video processed successfully! Session saved.")

                if video_path and os.path.exists(video_path):
                    st.video(video_path)

                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total Frames/Reps", total)
                col2.metric("Good", correct)
                col3.metric("Poor", incorrect)
                col4.metric("Accuracy", f"{acc:.1f}%")

                ai = get_ai_feedback(exercise.lower(), {
                    "total": total,
                    "correct": correct,
                    "incorrect": incorrect,
                    "accuracy": acc,
                    "avg_angle": avg_angle if 'avg_angle' in locals() else 0
                })
                st.markdown("### 🤖 AI Feedback")
                st.info(ai)

    elif mode == "Live Camera":
        st.subheader(f"🎥 Live {exercise} Session")

        if "run_live" not in st.session_state:
            st.session_state.run_live = False
        if "live_result" not in st.session_state:
            st.session_state.live_result = None
        if "start_time" not in st.session_state:
            st.session_state.start_time = None

        col_start, col_stop, col_timer = st.columns([1,1,3])
        with col_start:
            start_btn = st.button("▶ Start Live", use_container_width=True)
        with col_stop:
            stop_btn = st.button("⏹ Stop Live", use_container_width=True)

        col_video, col_space = st.columns([4, 1])
        video_placeholder = col_video.empty()
        timer_placeholder = col_timer.empty()

        if start_btn:
            st.session_state.run_live = True
            st.session_state.start_time = time.time()
            st.session_state.start_dt = datetime.now()
            
        if stop_btn:
            st.session_state.run_live = False

        if st.session_state.run_live:
            if exercise == "Jumping Jacks":
                live_gen = live_jumping_jacks()
            elif exercise == "Cobra Stretch":
                live_gen = live_cobra()
            elif exercise == "Side Plank":
                live_gen = live_side_plank()
            elif exercise == "Plank":
                live_gen = live_plank()
            elif exercise == "Mountain Climbers":
                live_gen = live_mountain()
            elif exercise == "Push-ups":
                live_gen = run_pushup_live()
            elif exercise == "Squats":
                live_gen = run_squat_live()
            elif exercise == "Standing March":
                live_gen = live_standing_march()
            elif exercise == "Lunges":
                live_gen = live_lunges()
            elif exercise == "Arm Circles":
                live_gen = live_arm_circles()
            elif exercise == "Standing Side Bends":
                live_gen = live_side_bends()

            for output in live_gen:
                if output is None:
                    break

                frame, total, correct, incorrect, acc, angles = output

                video_placeholder.image(
                    frame,
                    channels="BGR",
                    use_container_width=True
                )
                
                elapsed = int(time.time() - st.session_state.start_time)
                mins, secs = divmod(elapsed, 60)
                timer_placeholder.markdown(f"**⏱️ Timer: {mins:02d}:{secs:02d}**")

                st.session_state.live_result = (total, correct, incorrect, acc)

                if not st.session_state.run_live:
                    break
            
            # Auto stop when stream finishes or closed
            # Record stop time
            end_dt = datetime.now()
            duration = (end_dt - st.session_state.start_dt).total_seconds() / 60.0
            
            # Fallback if no frames were processed
            if st.session_state.live_result:
                total, correct, incorrect, acc = st.session_state.live_result
            else:
                total, correct, incorrect, acc = 0, 0, 0, 0.0
                
            save_session(user_id, exercise, max(0.1, duration), total, correct, incorrect, acc, st.session_state.start_dt.date(), st.session_state.start_dt.time(), end_dt.time())
            st.session_state.live_result = (total, correct, incorrect, acc, duration)
            st.session_state.start_time = None # Reset
            st.rerun()

        # ===== AFTER STOP =====
        if not st.session_state.run_live and st.session_state.live_result and len(st.session_state.live_result) == 5:
            total, correct, incorrect, acc, dur = st.session_state.live_result

            col1, col2, col3, col4, col5 = st.columns(5)
            col1.metric("Duration", f"{dur:.1f} mins")
            col2.metric("Total Reps/Frames", total)
            col3.metric("Good", correct)
            col4.metric("Poor", incorrect)
            col5.metric("Accuracy", f"{acc:.1f}%")

            ai = get_ai_feedback(exercise.lower(), {
                "total": total,
                "correct": correct,
                "incorrect": incorrect,
                "accuracy": acc,
                "avg_angle": 0
            })

            st.markdown("### 🤖 AI Feedback")
            st.info(ai)
