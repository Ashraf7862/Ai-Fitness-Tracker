# 🏋️ AI Fitness Tracker

An AI-powered fitness tracking web application that uses computer vision and human pose estimation to monitor exercise movements, count repetitions, and provide posture feedback. Users can perform live workouts, track their progress, and manage personalized workout plans.

## ✨ Features

- **Live Workout Tracking:** Use your webcam to monitor exercises in real time.
- **Human Pose Estimation:** Detect body landmarks using MediaPipe.
- **Exercise Rep Counting:** Automatically count repetitions based on movement patterns and joint angles.
- **Posture Feedback:** Get feedback on exercise form to help improve workout technique.
- **Workout Plans:** Generate and manage personalized workout plans.
- **Workout History:** Track completed workout sessions and fitness progress.
- **Dashboard:** View workout statistics and activity information.
- **Video Upload:** Upload recorded exercise videos for workout analysis.
- **User Authentication:** Register, log in, and manage your fitness profile.

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Languages | Python, JavaScript |
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Computer Vision | OpenCV, MediaPipe |
| Numerical Processing | NumPy |
| Database | SQLite |
| ORM | SQLAlchemy |
| API Communication | Axios |

## 🧠 How It Works

1. **User Authentication:** Users register or log in to access their fitness dashboard.
2. **Workout Selection:** Users select an exercise or follow their generated workout plan.
3. **Live Camera Access:** The frontend accesses the webcam using the browser's camera API.
4. **Pose Estimation:** MediaPipe identifies body landmarks and tracks body movements.
5. **Movement Analysis:** Exercise-specific Python logic uses body landmarks and joint angles to identify movement patterns.
6. **Rep Counting:** The system detects completed repetitions based on exercise movements.
7. **Posture Feedback:** The application provides feedback to help users improve their exercise form.
8. **Progress Tracking:** Workout information is stored and displayed through the dashboard and workout history.

## 🏃 Supported Exercises

The application includes exercise-specific tracking logic for:

- Push-ups
- Squats
- Plank
- Side Plank
- Lunges
- Jumping Jacks
- Crunches
- Mountain Climbers
- Arm Circles
- Cobra Stretch
- Side Bends
- Standing March

## 📂 Project Structure

```text
AI-Fitness-Tracker/
│
├── backend/
│   ├── api/
│   ├── core/
│   ├── routes/
│   ├── services/
│   │   └── exercises/
│   ├── main.py
│   └── schemas.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── pages/
│   │   └── services/
│   ├── package.json
│   └── index.html
│
├── .gitignore
└── README.md
```

## ⚙️ Getting Started

### Prerequisites

Make sure you have installed:

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Ashraf7862/Ai-Fitness-Tracker.git
cd Ai-Fitness-Tracker
```

### 2. Set Up the Backend

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the required Python packages:

```bash
pip install fastapi "uvicorn[standard]" sqlalchemy pydantic-settings "python-jose[cryptography]" "passlib[bcrypt]" email-validator python-multipart opencv-python mediapipe numpy
```

Start the FastAPI server from the project root:

```bash
uvicorn backend.main:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

FastAPI API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Set Up the Frontend

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the React development server:

```bash
npm run dev
```

Open the local URL displayed in your terminal to access the application.

**Note:** Keep both the backend and frontend servers running while using the application. Allow camera access when prompted by your browser to use live workout tracking.

## 🔮 Future Improvements

- Enhanced exercise recognition and movement analysis.
- More detailed workout performance analytics.
- Additional exercise categories and workout plans.
- Improved personalized fitness recommendations.

## 👨‍💻 Author

**Ashraf Khan J**

GitHub: [Ashraf7862](https://github.com/Ashraf7862)

---

⭐ If you find this project interesting, consider giving the repository a star!
