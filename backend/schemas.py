from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import date, datetime, time

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserProfileBase(BaseModel):
    gender: Optional[str] = None
    age: Optional[int] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    working_hours: Optional[float] = None
    preferred_time: Optional[str] = None
    fitness_goal: Optional[str] = None
    plan_duration: Optional[int] = None
    fitness_level: Optional[str] = None

class UserProfileCreate(UserProfileBase):
    pass

class UserProfileResponse(UserProfileBase):
    id: int
    user_id: int
    class Config:
        from_attributes = True

class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    profile: Optional[UserProfileResponse] = None
    class Config:
        from_attributes = True
