import streamlit as st
import json
from datetime import datetime
from database import SessionLocal
from models import DailyPlan
from exercise_pages.exercise_view import render_exercise_view, EXERCISE_INFO

def render_daily_task(user_id: int):
    st.markdown("<h2 class='title-ultra'>Today's Task</h2>", unsafe_allow_html=True)
    
    db = SessionLocal()
    try:
        today = datetime.now().date()
        daily_plan = db.query(DailyPlan).filter(
            DailyPlan.plan.has(user_id=user_id),
            DailyPlan.date == today
        ).first()

        if not daily_plan:
            st.info("No tasks assigned for today. Go hit the Free Workout mode!")
            return

        if daily_plan.completion_status == "Completed":
            st.success("🎉 You have completed all your tasks for today! Great job!")
            return

        exercises = json.loads(daily_plan.exercises)
        
        # UI State for locking
        if "current_task_idx" not in st.session_state:
            st.session_state.current_task_idx = 0

        current_idx = st.session_state.current_task_idx

        st.progress(current_idx / len(exercises))
        st.markdown(f"<p style='text-align:center;'>Progress: {current_idx}/{len(exercises)} completed</p>", unsafe_allow_html=True)

        st.markdown("---")
        
        for idx, ex in enumerate(exercises):
            is_active = idx == current_idx
            is_completed = idx < current_idx
            
            icon = "✔" if is_completed else ("➡" if is_active else "🔒")
            color = "#00f5c3" if is_completed else ("#4facfe" if is_active else "#555")
            
            bg = "rgba(79, 172, 254, 0.15)" if is_active else "rgba(255,255,255,0.02)"
            border_left = "5px solid #00f2fe" if is_active else f"5px solid {color}"
            shadow = "0 0 15px rgba(79, 172, 254, 0.4)" if is_active else "none"
            opacity = "0.5" if not is_completed and not is_active else "1.0"

            with st.container():
                st.markdown(f"""
<div class="glass-card" style="background: {bg}; border-left: {border_left}; box-shadow: {shadow}; opacity: {opacity}; transition: all 0.5s ease; margin-bottom: 15px;">
<h3 style="margin: 0; display: inline-block;">{icon} <span style="color:{'#fff' if is_active else '#bbb'}">{ex['name']}</span></h3>
<span style="float: right; color: #00f5c3; font-weight: bold; background: rgba(0, 245, 195, 0.1); padding: 5px 15px; border-radius: 20px;">🎯 {ex['target']} {ex['type']}</span>
</div>
""", unsafe_allow_html=True)
                
                if is_active:
                    st.write("---")
                    # Render the exercise component
                    render_exercise_view(
                        user_id, 
                        mode="daily", 
                        exercise_name=ex['name'], 
                        target_reps=ex['target'] if ex['type'] == 'reps' else None, 
                        target_duration=ex['target'] if ex['type'] == 'time' else None
                    )
                    
                    # Logic to move to next task
                    # In real app, we check if st.session_state.live_result met the target
                    # Here we provide a manual override for demo:
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("Mark as Done (Bypass)"):
                            st.session_state.current_task_idx += 1
                            if st.session_state.current_task_idx >= len(exercises):
                                daily_plan.completion_status = "Completed"
                                db.commit()
                            st.rerun()
                    with col2:
                        # Auto check if session state has the result
                        if "live_result" in st.session_state and st.session_state.live_result:
                            # result is (total, correct, incorrect, acc, dur)
                            res = st.session_state.live_result
                            if len(res) == 5:
                                total, correct, incorrect, acc, dur = res
                                success = False
                                if ex['type'] == 'reps':
                                    success = correct >= ex['target']
                                elif ex['type'] == 'time':
                                    success = (dur * 60) >= ex['target']
                                    
                                if success:
                                    st.success("Target reached!")
                                    st.session_state.current_task_idx += 1
                                    if st.session_state.current_task_idx >= len(exercises):
                                        daily_plan.completion_status = "Completed"
                                        db.commit()
                                    st.session_state.live_result = None # Clear it
                                    st.rerun()
                                else:
                                    st.warning("Keep trying, target not reached yet.")

    finally:
        db.close()
