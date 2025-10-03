"""
Animal Rescue Network - Working Models (Simplified)
Compatible with current Pydantic version
"""
from pydantic import BaseModel, validator
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    REPORTER = "reporter"
    RESCUER = "rescuer"
    DOCTOR = "doctor"
    NGO = "ngo"
    DONOR = "donor"


class AlertStatus(str, Enum):
    OPEN = "open"
    ASSIGNED = "assigned"
    RESOLVED = "resolved"


class AnimalType(str, Enum):
    DOG = "dog"
    CAT = "cat"
    COW = "cow"
    BIRD = "bird"
    OTHER = "other"


# Basic User Model
class UserBase(BaseModel):
    name: str
    email: str
    phone: str
    role: UserRole
    location: Optional[str] = None

    @validator('email')
    def validate_email(cls, v):
        if '@' not in v or '.' not in v:
            raise ValueError('Invalid email format')
        return v.lower()


class UserCreate(UserBase):
    password: str


class User(UserBase):
    id: str
    created_at: datetime
    alerts_reported: int = 0
    alerts_resolved: int = 0


# Basic Alert Model
class AlertBase(BaseModel):
    animal_type: AnimalType
    condition: str
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    description: str


class AlertCreate(AlertBase):
    reporter_name: str


class Alert(AlertBase):
    id: str
    reporter_id: str
    reporter_name: str
    status: AlertStatus = AlertStatus.OPEN
    created_at: datetime


# Response Models
class ResponseBase(BaseModel):
    success: bool
    message: str
    data: Optional[Dict] = None


class PlatformStats(BaseModel):
    total_users: int
    total_alerts: int
    resolved_alerts: int
    rescuers: int
    doctors: int
    ngos: int
    success_rate: float
