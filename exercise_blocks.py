import streamlit as st
from exercise_pages.exercise_view import render_exercise_view, EXERCISE_INFO

EXERCISE_ICONS = {
    "Jumping Jacks": "🤸",
    "Cobra Stretch": "🐍",
    "Side Plank": "📐",
    "Plank": "📏",
    "Squats": "🦵",
    "Mountain Climbers": "⛰️",
    "Push-ups": "🦖",
    "Standing March": "🚶",
    "Lunges": "🦿",
    "Arm Circles": "🌀",
    "Standing Side Bends": "🕺"
}

def render_exercise_blocks(user_id: int):
    st.markdown("<h2 class='title-ultra'>Free Workout Mode</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #aaa; margin-bottom: 30px;'>Choose an exercise to practice freely without plan constraints.</p>", unsafe_allow_html=True)
    
    if "selected_exercise_free" in st.session_state and st.session_state.selected_exercise_free:
        if st.button("⬅ Back to All Exercises"):
            st.session_state.selected_exercise_free = None
            st.rerun()
        
        # Wrapper call
        render_exercise_view(user_id, mode="free")
        return

    # Render Grid of blocks
    exercises = list(EXERCISE_INFO.keys())
    
    cols = st.columns(3)
    for index, ex_name in enumerate(exercises):
        info = EXERCISE_INFO[ex_name]
        icon = EXERCISE_ICONS.get(ex_name, "⭐")
        
        with cols[index % 3]:
            st.markdown(f"""
            <div class="glass-card" style="margin-bottom: 10px; text-align: center; height: 180px; display: flex; flex-direction: column; justify-content: center;">
                <h1 style="font-size: 40px; margin: 0;">{icon}</h1>
                <h3 style="color: #4facfe; margin: 10px 0 5px 0; font-size: 20px;">{ex_name}</h3>
                <p style="font-size: 13px; color: #ccc; margin: 0;">🎯 {info['target']}</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"Start {ex_name}", key=f"btn_{ex_name}", use_container_width=True):
                st.session_state.selected_exercise_free = ex_name
                st.rerun()
