import streamlit as st
import time

def render_avatar(streak: int, missed_days: int):
    st.markdown("### 🧬 Your Fitness Transformation")
    
    # Calculate fitness level based on simple logic
    level = 3 # default
    if streak >= 10:
        level = 5
    elif streak >= 3:
        level = 4
    elif missed_days >= 5:
        level = 1
    elif missed_days >= 2:
        level = 2
        
    avatars = {
        1: "🧍 (Needs Consistency)",
        2: "🚶 (Getting Started)",
        3: "🏃 (Active & Moving)",
        4: "🏋️ (Strong & Consistent)",
        5: "🦸 (Unstoppable)"
    }
    
    current_avatar = avatars[level]
    emoji = current_avatar.split(' ')[0]
    desc = " ".join(current_avatar.split(' ')[1:])
    
    avatar_html = f"""
    <div class="glass-card" style="height:100%; display:flex; flex-direction:column; justify-content:center; align-items:center;">
        <div style="font-size: 80px; text-align: center; padding: 20px; background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, transparent 60%); border-radius: 50%; animation: floatA 3s ease-in-out infinite; margin-bottom: 10px;">
            {emoji}
        </div>
        <p style="text-align:center; color:#00f5c3; font-weight:bold; margin:0;">{desc}</p>
        <style>
        @keyframes floatA {{
            0% {{ transform: translateY(0px); }}
            50% {{ transform: translateY(-10px); }}
            100% {{ transform: translateY(0px); }}
        }}
        </style>
    </div>
    """
    
    future_html = """
    <div class="glass-card" style="height:100%; display:flex; flex-direction:column; justify-content:center; align-items:center; border: 1px solid #00f2fe; box-shadow: 0 0 30px rgba(0,242,254,0.3);">
        <div style="font-size: 100px; text-align: center; padding: 20px; background: radial-gradient(circle, rgba(0,242,254,0.2) 0%, transparent 70%); border-radius: 50%; animation: pulseA 1s ease-in-out infinite, glowA 2s infinite alternate; margin-bottom: 10px;">
            🏆✨
        </div>
        <p style="text-align:center; color:#00f2fe; font-weight:bold; letter-spacing: 1px; margin:0;">Your Ideal Transformed Self!</p>
        <style>
    @keyframes pulseA {{
        0% {{ transform: scale(1); }}
        50% {{ transform: scale(1.1); }}
        100% {{ transform: scale(1); }}
    }}
    @keyframes glowA {{
        from {{ text-shadow: 0 0 10px #00f2fe, 0 0 20px #00f2fe; }}
        to {{ text-shadow: 0 0 20px #00f2fe, 0 0 30px #00f2fe, 0 0 40px #02f78e; }}
    }}
    </style>
    """
    
    # We use a container to swap the HTML
    container = st.empty()
    container.markdown(avatar_html, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        if st.button("✨ See Your Future Self ✨", use_container_width=True):
            container.empty()
            container.markdown(future_html, unsafe_allow_html=True)
            time.sleep(3)
            container.empty()
            container.markdown(avatar_html, unsafe_allow_html=True)
