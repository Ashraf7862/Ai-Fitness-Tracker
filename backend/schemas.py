from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Name cannot be empty.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not v or len(v) < 4:
            raise ValueError("Password must be at least 4 characters long.")
        return v


class Token(BaseModel):
    access_token: str
    token_type: str


class UserProfileBase(BaseModel):
    gender: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=10, le=100)
    weight: Optional[float] = Field(default=None, ge=20.0, le=300.0)
    height: Optional[float] = Field(default=None, ge=80.0, le=250.0)
    working_hours: Optional[float] = Field(default=None, ge=0.0, le=24.0)
    preferred_time: Optional[str] = None
    fitness_goal: Optional[str] = None
    plan_duration: Optional[int] = Field(default=None, ge=1, le=12)
    fitness_level: Optional[str] = None


class UserProfileCreate(UserProfileBase):
    gender: str
    age: int = Field(ge=10, le=100)
    weight: float = Field(ge=20.0, le=300.0)
    height: float = Field(ge=80.0, le=250.0)
    fitness_goal: str
    plan_duration: int = Field(default=1, ge=1, le=12)
    fitness_level: str


class UserProfileResponse(UserProfileBase):
    id: int
    user_id: int
    model_config = ConfigDict(from_attributes=True)


class UserProfileSaveResponse(UserProfileResponse):
    has_active_plan: bool
    plan_generated: bool
    plan_summary: Optional[dict[str, Any]] = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    profile: Optional[UserProfileResponse] = None
    model_config = ConfigDict(from_attributes=True)
