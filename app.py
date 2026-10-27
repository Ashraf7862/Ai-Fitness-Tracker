import streamlit as st
import os

from auth import login_user, register_user
from database import init_db, SessionLocal
from dashboard import render_dashboard
from exercise_pages.exercise_view import render_exercise_view
from exercise_blocks import render_exercise_blocks
from daily_task_controller import render_daily_task
from models import UserProfile
import time

# ================== ULTRA UI THEME ==================
st.set_page_config(page_title="AI Fitness Pro", layout="wide", page_icon="🏋️")

ultra_css = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;800&display=swap');
.stApp {
    background: radial-gradient(circle at top, #0b132b, #1c2541, #3a506b);
    font-family: 'Poppins', sans-serif;
    color: white;
}
.title-ultra {
    font-size: 48px;
    font-weight: 800;
    text-align: center;
    margin-bottom: 5px;
    background: linear-gradient(90deg,#4facfe,#00f5c3,#00f2fe,#02f78e);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-shadow: 0 0 20px rgba(79, 172, 254, 0.4);
}
.subtitle-ultra {
    text-align: center;
    font-size: 20px;
    margin-bottom: 35px;
    color: #e2e8f0;
}
.glass-card {
    background: rgba(255,255,255,0.05);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 20px;
    padding: 20px;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
    transition: transform 0.3s ease, box-shadow 0.3s ease;
}
.glass-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 40px 0 rgba(79, 172, 254, 0.2);
    border: 1px solid rgba(79, 172, 254, 0.3);
}
.glow-text-cyan {
    color: #4facfe;
    text-shadow: 0 0 10px rgba(79,172,254,0.6);
    font-weight: 800;
}
.glow-text-green {
    color: #00f5c3;
    text-shadow: 0 0 10px rgba(0,245,195,0.6);
    font-weight: 800;
}
progress {
    border-radius: 10px;
    width: 100%;
    height: 12px;
    box-shadow: 0 0 10px rgba(79,172,254,0.3);
}
progress::-webkit-progress-bar {
    background-color: rgba(255,255,255,0.1);
    border-radius: 10px;
}
progress::-webkit-progress-value {
    background: linear-gradient(90deg, #4facfe, #00f2fe);
    border-radius: 10px;
}
[data-testid="stSidebar"] {
    background: rgba(255,255,255,0.05);
    backdrop-filter: blur(15px);
    border-right: 1px solid rgba(255,255,255,0.05);
}
.stButton>button {
    background: linear-gradient(90deg,#4facfe,#00f2fe);
    color: white;
    border: none;
    border-radius: 12px;
    font-weight: 600;
    transition: all 0.3s ease;
}
.stButton>button:hover {
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(0,242,254,0.4);
}
</style>
"""
st.markdown(ultra_css, unsafe_allow_html=True)

# Initialize Database
try:
    init_db()
except:
    pass

# ================= AUTHENTICATION FLOW =================
if "user_id" not in st.session_state:
    st.session_state.user_id = None
    st.session_state.user_name = None

def logout():
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.rerun()

if st.session_state.user_id is None:
    st.markdown("<div class='title-ultra'>AI Fitness Platform</div>", unsafe_allow_html=True)
    st.markdown("<div class='subtitle-ultra'>Unlock Your True Potential with AI</div>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab1, tab2 = st.tabs(["Login", "Register"])
        
        with tab1:
            st.subheader("Login to Your Account")
            l_email = st.text_input("Email", key="l_email")
            l_password = st.text_input("Password", type="password", key="l_password")
            if st.button("Login"):
                user = login_user(l_email, l_password)
                if user:
                    st.session_state.user_id = user.id
                    st.session_state.user_name = user.name
                    st.success("Login successful!")
                    st.rerun()
                else:
                    st.error("Invalid email or password.")
                    
        with tab2:
            st.subheader("Create a New Account")
            r_name = st.text_input("Full Name", key="r_name")
            r_email = st.text_input("Email", key="r_email")
            r_password = st.text_input("Password", type="password", key="r_password")
            if st.button("Register"):
                if not r_name or not r_email or not r_password:
                    st.error("Please fill in all fields.")
                else:
                    success, msg = register_user(r_name, r_email, r_password)
                    if success:
                        st.success(msg + ". You can now log in.")
                    else:
                        st.error(msg)
    st.stop()


# ================= MAIN APPLICATION =================
# Check for User Profile
db = SessionLocal()
try:
    user_profile = db.query(UserProfile).filter(UserProfile.user_id == st.session_state.user_id).first()
finally:
    db.close()

if not user_profile:
    st.markdown("<h2 class='title-ultra'>Complete Your Profile</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #aaa;'>Let's personalize your AI fitness journey.</p>", unsafe_allow_html=True)
    with st.form("profile_form"):
        col1, col2 = st.columns(2)
        with col1:
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            age = st.number_input("Age", min_value=10, max_value=100, value=25)
            weight = st.number_input("Weight (kg)", min_value=30.0, max_value=200.0, value=70.0)
            height = st.number_input("Height (cm)", min_value=100.0, max_value=250.0, value=170.0)
            working_hours = st.number_input("Working/Study hours per day", min_value=0.0, max_value=24.0, value=8.0)
        with col2:
            preferred_time = st.selectbox("Preferred Workout Time", ["Morning", "Evening", "Night"])
            fitness_goal = st.selectbox("Fitness Goal", ["Fat loss", "Muscle gain", "General fitness", "Strength", "Flexibility"])
            plan_duration = st.selectbox("Plan Duration (Months)", [1, 2, 6])
            fitness_level = st.selectbox("Fitness Level", ["Beginner", "Intermediate", "Advanced"])

        submitted = st.form_submit_button("Start My Transformation")
        if submitted:
            db_submit = SessionLocal()
            try:
                new_profile = UserProfile(
                    user_id=st.session_state.user_id,
                    gender=gender,
                    age=age,
                    weight=weight,
                    height=height,
                    working_hours=working_hours,
                    preferred_time=preferred_time,
                    fitness_goal=fitness_goal,
                    plan_duration=plan_duration,
                    fitness_level=fitness_level
                )
                db_submit.add(new_profile)
                db_submit.commit()
                # We will call plan generator here soon
                try:
                    from planner import generate_workout_plan
                    generate_workout_plan(st.session_state.user_id)
                except ImportError:
                    pass
                st.success("Profile saved! Generating your personalized plan...")
                time.sleep(2)
                st.rerun()
            except Exception as e:
                db_submit.rollback()
                st.error(f"Error saving profile: {e}")
            finally:
                db_submit.close()
    st.stop()


st.sidebar.title(f"👋 Welcome, {st.session_state.user_name.split()[0]}!")
st.sidebar.markdown("---")

nav_choice = st.sidebar.radio("Navigation", ["📊 Dashboard", "🏋️ Workout", "✅ Daily Task", "👤 Profile"])

st.sidebar.markdown("---")
if st.sidebar.button("🚪 Logout"):
    logout()

if nav_choice == "📊 Dashboard":
    render_dashboard(st.session_state.user_id)
elif nav_choice == "🏋️ Workout":
    render_exercise_blocks(st.session_state.user_id)
elif nav_choice == "✅ Daily Task":
    render_daily_task(st.session_state.user_id)
elif nav_choice == "👤 Profile":
    st.markdown("<h2 class='title-ultra'>User Profile</h2>", unsafe_allow_html=True)
    
    from dashboard import get_user_workouts, calculate_streaks
    from avatar_system import render_avatar
    
    workouts = get_user_workouts(st.session_state.user_id)
    dates = [w.date for w in workouts] if workouts else []
    active_days, current_streak, longest_streak = calculate_streaks(dates)
    
    total_time = sum(w.duration_minutes for w in workouts) if workouts else 0

    colA, colB = st.columns([1, 2])
    
    with colA:
        st.markdown(f"""
<div class="glass-card" style="text-align:center; height:100%;">
<div style="width:80px; height:80px; border-radius:50%; background:linear-gradient(45deg, #4facfe, #00f2fe); margin:0 auto 10px auto; display:flex; justify-content:center; align-items:center; font-size:35px; color:#fff;">
👤
</div>
<h2 style="margin:0; color:#fff;">{st.session_state.user_name}</h2>
<p style="color:#00f5c3; font-weight:bold; margin-top:5px;">AI Fitness Pro Member</p>
<hr style="border-color:rgba(255,255,255,0.1);"/>
<div style="display:flex; justify-content:space-around; align-items:center; margin-top:15px;">
<div>
<h1 class="glow-text-cyan" style="margin:0;">{len(workouts)}</h1>
<span style="font-size:12px; color:#aaa;">Workouts</span>
</div>
<div>
<h1 class="glow-text-cyan" style="margin:0;">{int(total_time)}</h1>
<span style="font-size:12px; color:#aaa;">Mins</span>
</div>
</div>
</div>
""", unsafe_allow_html=True)

    with colB:
        render_avatar(current_streak, 0)
    
    st.markdown("---")
    st.markdown("### 🏆 Consistency Timeline")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
<div class="glass-card" style="text-align:center;">
<p style="color:#aaa; margin:0;">Active Days</p>
<h2 style="color:#00f5c3; margin:0;">{active_days}</h2>
</div>
""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
<div class="glass-card" style="text-align:center;">
<p style="color:#aaa; margin:0;">Current Streak</p>
<h2 style="color:#4facfe; margin:0;">{current_streak} <span style="font-size:16px;">🔥</span></h2>
</div>
""", unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
<div class="glass-card" style="text-align:center;">
<p style="color:#aaa; margin:0;">Longest Streak</p>
<h2 style="color:#02f78e; margin:0;">{longest_streak} <span style="font-size:16px;">⭐</span></h2>
</div>
""", unsafe_allow_html=True)

    # Simulated Heatmap generator purely via CSS Grids
    heatmap_html = "<div style='display:grid; grid-template-columns:repeat(14, 1fr); gap:5px; align-items:center; justify-content:center; margin-top:20px;'>"
    today_date = __import__('datetime').datetime.now().date()
    for i in range(28, 0, -1):
        cell_date = today_date - __import__('datetime').timedelta(days=i-1)
        if cell_date in dates:
            heatmap_html += "<div style='width:20px; height:20px; background:#00f5c3; border-radius:4px; box-shadow:0 0 5px rgba(0,245,195,0.4);' title='"+str(cell_date)+"'></div>"
        else:
            heatmap_html += "<div style='width:20px; height:20px; background:rgba(255,255,255,0.05); border-radius:4px;' title='"+str(cell_date)+"'></div>"
    heatmap_html += "</div>"

    st.markdown(f"""
<div class="glass-card" style="margin-top:20px;">
<h3 style="margin:0; text-align:center; color:#fff;">28-Day Activity Heatmap</h3>
{heatmap_html}
</div>
""", unsafe_allow_html=True)

# ================= FOOTER =================
st.markdown(
    "<p style='text-align:center;margin-top:40px;color:#94a3b8;font-size:14px;'>Made with ❤️ by AI Fitness Tracker</p>",
    unsafe_allow_html=True
)
