from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Date, Time, Text
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import json

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    profile = relationship("UserProfile", back_populates="user", uselist=False)
    workouts = relationship("WorkoutSession", back_populates="user")
    plans = relationship("WorkoutPlan", back_populates="user")

class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    gender = Column(String) # Male / Female / Other
    age = Column(Integer)
    weight = Column(Float)
    height = Column(Float)
    working_hours = Column(Float)
    preferred_time = Column(String) # Morning / Evening / Night
    fitness_goal = Column(String) # Fat loss / Muscle gain / General fitness / Strength / Flexibility
    plan_duration = Column(Integer) # In months (1, 2, 6)
    fitness_level = Column(String) # Beginner / Intermediate / Advanced
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="profile")

class WorkoutPlan(Base):
    __tablename__ = "workout_plans"

    plan_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    goal = Column(String)
    total_days = Column(Integer)

    user = relationship("User", back_populates="plans")
    daily_plans = relationship("DailyPlan", back_populates="plan", cascade="all, delete-orphan")

class DailyPlan(Base):
    __tablename__ = "daily_plans"

    day_id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("workout_plans.plan_id"), nullable=False)
    date = Column(Date, nullable=False)
    exercises = Column(Text) # JSON string of ordered exercises
    required_duration = Column(Float)
    required_calories = Column(Float)
    completion_status = Column(String, default="Pending") # Pending / Completed / Missed

    plan = relationship("WorkoutPlan", back_populates="daily_plans")

class WorkoutSession(Base):
    __tablename__ = "workout_sessions"
    
    session_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    exercise_name = Column(String, nullable=False)
    duration_minutes = Column(Float, nullable=False)
    total_reps = Column(Integer, default=0)
    correct_reps = Column(Integer, default=0)
    incorrect_reps = Column(Integer, default=0)
    accuracy = Column(Float, default=0.0)
    date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    
    user = relationship("User", back_populates="workouts")
