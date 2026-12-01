import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
from routes import auth, dashboard, profile, workout

# Ensure database tables exist without altering existing records
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Fitness API")

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(profile.router, prefix="/api/profile", tags=["profile"])
app.include_router(workout.router, prefix="/api/workout", tags=["workout"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "Welcome to the AI Fitness API"}
