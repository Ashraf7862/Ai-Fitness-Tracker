import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy.orm import Session
from database import SessionLocal
from models import WorkoutSession, UserProfile, DailyPlan
from calorie_engine import calculate_bmr, calculate_daily_targets, calculate_session_calories
from datetime import datetime, timedelta
import json

def get_user_workouts(user_id: int):
    db: Session = SessionLocal()
    try:
        workouts = db.query(WorkoutSession).filter(WorkoutSession.user_id == user_id).order_by(WorkoutSession.date.desc()).all()
        return workouts
    finally:
        db.close()

def calculate_streaks(dates):
    if not dates: return 0, 0, 0
    unique_dates = sorted(list(set(dates)), reverse=True)
    active_days = len(unique_dates)
    current_streak = 0
    longest_streak = 0
    temp_streak = 1
    today = datetime.now().date()
    
    if unique_dates and (today - unique_dates[0]).days <= 1:
        current_streak = 1
        for i in range(len(unique_dates) - 1):
            if (unique_dates[i] - unique_dates[i+1]).days == 1:
                current_streak += 1
            else: break
                
    if len(unique_dates) > 0:
        longest_streak = 1
        for i in range(len(unique_dates) - 1):
            if (unique_dates[i] - unique_dates[i+1]).days == 1:
                temp_streak += 1
                longest_streak = max(longest_streak, temp_streak)
            else: temp_streak = 1
    return active_days, current_streak, longest_streak

def render_dashboard(user_id: int):
    st.markdown("<h1 class='title-ultra'>Dashboard Overview</h1>", unsafe_allow_html=True)
    
    db: Session = SessionLocal()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
        today_date = datetime.now().date()
        daily_plans = db.query(DailyPlan).filter(DailyPlan.plan.has(user_id=user_id)).all()
        today_plan = next((p for p in daily_plans if p.date == today_date), None)
        workouts = db.query(WorkoutSession).filter(WorkoutSession.user_id == user_id).order_by(WorkoutSession.date.desc()).all()
    finally:
        db.close()

    # Calculation logic for top cards
    dates = [w.date for w in workouts]
    _, current_streak, _ = calculate_streaks(dates)
    
    today_workouts = [w for w in workouts if w.date == today_date]
    today_correct = sum(w.correct_reps for w in today_workouts)
    today_incorrect = sum(w.incorrect_reps for w in today_workouts)
    today_total = today_correct + today_incorrect
    today_acc = (today_correct / today_total * 100) if today_total > 0 else 0.0

    total_burn = 0
    burn_goal = 300
    if profile:
        bmr = calculate_bmr(profile.gender, profile.weight, profile.height, profile.age)
        _, burn_goal = calculate_daily_targets(bmr, profile.fitness_goal)
        total_burn = sum(calculate_session_calories(w.exercise_name, w.duration_minutes, profile.weight) for w in today_workouts)
    
    burn_pct = min(100, (total_burn / (burn_goal if burn_goal > 0 else 1)) * 100)

    # 7-day progress
    start_of_week = today_date - timedelta(days=today_date.weekday())
    week_dates = [start_of_week + timedelta(days=i) for i in range(7)]
    week_letters = ["M", "T", "W", "T", "F", "S", "S"]
    worked_out_dates = set(dates)
    
    streak_html = ""
    for idx, d in enumerate(week_dates):
        color = "#00f5c3" if d in worked_out_dates else "rgba(255,255,255,0.1)"
        border = "2px solid #4facfe" if d == today_date else "none"
        streak_html += f"<div style='display:flex; flex-direction:column; align-items:center;'><div style='width:25px; height:25px; border-radius:50%; background:{color}; margin-bottom:5px; border:{border};'></div><span style='font-size:12px; color:#aaa;'>{week_letters[idx]}</span></div>"

    # --- 1. TOP METRIC CARDS ---
    st.markdown("### 🔥 Real-time Analytics")
    colA, colB, colC = st.columns(3)
    
    with colA:
        st.markdown(f"""
<div class="glass-card" style="height:190px;">
<h3 style="margin:0; font-size:18px; color:#aaa;">🔥 Current Streak</h3>
<h1 class="glow-text-cyan" style="margin:5px 0 15px 0; font-size:42px;">{current_streak} <span style="font-size:20px; color:#aaa; font-weight:400; text-shadow:none;">Days</span></h1>
<div style="display:flex; justify-content:space-between; width:100%;">
{streak_html}
</div>
</div>
""", unsafe_allow_html=True)
        
    with colB:
        st.markdown(f"""
<div class="glass-card" style="height:190px;">
<h3 style="margin:0; font-size:18px; color:#aaa;">⚡ Calories Burned</h3>
<h1 class="glow-text-green" style="margin:5px 0 15px 0; font-size:42px;">{total_burn:.0f} <span style="font-size:20px; color:#aaa; font-weight:400; text-shadow:none;">/ {burn_goal:.0f} kcal</span></h1>
<progress value="{burn_pct}" max="100"></progress>
<p style="text-align:right; font-size:13px; color:#00f5c3; margin:5px 0 0 0;">🔥 {burn_pct:.1f}%</p>
</div>
""", unsafe_allow_html=True)

    # Calculate circular progress for accuracy
    circle_dasharray = 283
    circle_offset = circle_dasharray - (today_acc / 100) * circle_dasharray

    with colC:
        st.markdown(f"""
<div class="glass-card" style="height:190px; display:flex; justify-content:space-between; align-items:center;">
<div>
<h3 style="margin:0; font-size:18px; color:#aaa;">🎯 Today's Accuracy</h3>
<h1 style="margin:5px 0 5px 0; font-size:32px; color:#fff;">{today_correct} <span style="font-size:14px; color:#00f5c3;">Correct</span></h1>
<h1 style="margin:0 0 0 0; font-size:32px; color:#fff;">{today_incorrect} <span style="font-size:14px; color:#ff4b4b;">Incorrect</span></h1>
</div>
<div style="position:relative; width:100px; height:100px;">
<svg width="100" height="100" viewBox="0 0 100 100">
<circle cx="50" cy="50" r="45" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="10"/>
<circle cx="50" cy="50" r="45" fill="none" stroke="#4facfe" stroke-width="10" 
stroke-dasharray="{circle_dasharray}" stroke-dashoffset="{circle_offset}" stroke-linecap="round" 
transform="rotate(-90 50 50)"/>
</svg>
<div style="position:absolute; top:50%; left:50%; transform:translate(-50%, -50%); font-weight:bold; font-size:18px;">
{today_acc:.0f}%
</div>
</div>
</div>
""", unsafe_allow_html=True)
        
    st.write("")

    # --- 2. TODAY'S PLAN CARD ---
    if today_plan:
        exercises = json.loads(today_plan.exercises)
        total_tasks = len(exercises)
        completed_tasks = 0
        if "current_task_idx" in st.session_state:
            completed_tasks = st.session_state.current_task_idx
        if today_plan.completion_status == "Completed":
            completed_tasks = total_tasks
            
        plan_pct = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0

        exercises_html = ""
        for idx, ex in enumerate(exercises):
            is_done = idx < completed_tasks
            is_active = idx == completed_tasks and today_plan.completion_status != "Completed"
            
            color = "#00f5c3" if is_done else ("#4facfe" if is_active else "#555")
            icon = "✔" if is_done else ("➡" if is_active else "🔒")
            opacity = "0.5" if not is_done and not is_active else "1.0"
            bg = "rgba(79, 172, 254, 0.1)" if is_active else "transparent"
            
            exercises_html += f"<div style='display:flex; justify-content:space-between; padding:10px 15px; margin-bottom:5px; border-radius:10px; background:{bg}; border-left:4px solid {color}; opacity:{opacity};'><div style='font-weight:bold;'><span style='color:{color}; margin-right:8px;'>{icon}</span> {ex['name']}</div><div style='color:#aaa; font-size:14px;'>{ex['target']} {ex['type']}</div></div>"

        st.markdown(f"""
<div class="glass-card" style="margin-bottom:30px;">
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:15px;">
<h3 style="margin:0; color:#fff;">📅 Today's Plan</h3>
<span style="background:linear-gradient(90deg,#4facfe,#00f2fe); padding:5px 15px; border-radius:20px; font-weight:bold; font-size:14px;">
{today_plan.completion_status}
</span>
</div>
<progress value="{plan_pct}" max="100"></progress>
<div style="margin-top:20px;">
{exercises_html}
</div>
</div>
""", unsafe_allow_html=True)
    else:
        st.info("No specific plan generated for today.")

    # --- 3. CHARTS ---
    st.markdown("### 📊 Analytics Overview")
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        if daily_plans:
            status_counts = {"Completed": 0, "Pending": 0, "Missed": 0}
            for dp in daily_plans:
                if dp.completion_status in status_counts:
                    status_counts[dp.completion_status] += 1
            status_df = pd.DataFrame(list(status_counts.items()), columns=["Status", "Count"])
            fig_bar2 = px.bar(status_df, x="Status", y="Count", color="Status", template="plotly_dark", 
                              color_discrete_map={"Completed":"#00f5c3", "Pending":"#4facfe", "Missed":"#ff4b4b"},
                              title="Plan Completion Status")
            fig_bar2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_bar2, use_container_width=True)
        else:
            st.info("No plan data to display.")

    with col_chart2:
        if workouts:
            df = pd.DataFrame([{"Exercise": w.exercise_name} for w in workouts])
            freq_df = df["Exercise"].value_counts().reset_index()
            freq_df.columns = ["Exercise", "Count"]
            fig_pie = px.pie(freq_df, names="Exercise", values="Count", template="plotly_dark", hole=0.5,
                             color_discrete_sequence=["#4facfe", "#00f5c3", "#00f2fe", "#02f78e"],
                             title="Exercise Distribution")
            fig_pie.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No workout history found. Start exercising!")

    # Performance
    if workouts:
        df_perf = pd.DataFrame([{"Date": w.date, "Exercise": w.exercise_name, "Accuracy (%)": w.accuracy} for w in workouts])
        progress_df = df_perf.groupby(["Date", "Exercise"])["Accuracy (%)"].mean().reset_index()
        fig_line = px.line(progress_df, x="Date", y="Accuracy (%)", color="Exercise", markers=True, template="plotly_dark", title="Accuracy Progress Over Time",
                          color_discrete_sequence=px.colors.qualitative.Pastel)
        fig_line.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_line, use_container_width=True)
