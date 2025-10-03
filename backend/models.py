"""
Pydantic Models for Animal Rescue Network - Fixed Version
"""
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Literal, Any, Union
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
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class AnimalType(str, Enum):
    DOG = "dog"
    CAT = "cat"
    COW = "cow"
    BIRD = "bird"
    OTHER = "other"


class EmergencyLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# User Models
class UserBase(BaseModel):
    name: str
    email: str  # Using regular string instead of EmailStr
    phone: str
    role: UserRole
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    profile_image: Optional[str] = None
    is_verified: bool = False
    is_active: bool = True

    @validator('email')
    def validate_email(cls, v):
        if '@' not in v or '.' not in v:
            raise ValueError('Invalid email format')
        return v.lower()


class UserCreate(UserBase):
    password: str

    # Role-specific fields
    experience_years: Optional[int] = None  # For rescuers
    license_number: Optional[str] = None    # For doctors
    clinic_name: Optional[str] = None       # For doctors
    organization_name: Optional[str] = None # For NGOs
    registration_number: Optional[str] = None # For NGOs
    donation_preferences: Optional[Dict[str, Any]] = None # For donors


class User(UserBase):
    id: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    # Role-specific fields
    experience_years: Optional[int] = None
    license_number: Optional[str] = None
    clinic_name: Optional[str] = None
    organization_name: Optional[str] = None
    registration_number: Optional[str] = None
    donation_preferences: Optional[Dict[str, Any]] = None

    # Statistics
    alerts_reported: int = 0
    alerts_resolved: int = 0
    total_donations: float = 0.0
    rating: float = 0.0
    reviews_count: int = 0


# Alert Models
class AlertBase(BaseModel):
    animal_type: AnimalType
    condition: str
    emergency_level: EmergencyLevel
    location: str
    latitude: float
    longitude: float
    description: str
    reporter_contact: Optional[str] = None


class AlertCreate(AlertBase):
    photos: Optional[List[str]] = []


class Alert(AlertBase):
    id: str
    reporter_id: str
    reporter_name: str
    assigned_rescuer_id: Optional[str] = None
    assigned_rescuer_name: Optional[str] = None
    photos: List[str] = []
    status: AlertStatus = AlertStatus.OPEN
    created_at: datetime
    updated_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    # Tracking
    views_count: int = 0
    interested_rescuers: List[str] = []  # User IDs
    estimated_cost: Optional[float] = None
    actual_cost: Optional[float] = None


# Simplified models for immediate functionality
class DonationBase(BaseModel):
    amount: float
    currency: str = "USD"
    alert_id: Optional[str] = None
    message: Optional[str] = None


class DonationCreate(DonationBase):
    payment_method: str


class Donation(DonationBase):
    id: str
    donor_id: str
    donor_name: str
    transaction_id: str
    status: Literal["pending", "completed", "failed", "refunded"] = "pending"
    created_at: datetime
    processed_at: Optional[datetime] = None


# Response Models
class ResponseBase(BaseModel):
    success: bool
    message: str
    data: Optional[Union[Dict[str, Any], List[Any], str, int, float]] = None


class PaginatedResponse(BaseModel):
    items: List[Union[Alert, User, Donation]]
    total: int
    page: int
    per_page: int
    pages: int


class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: User


class PlatformStats(BaseModel):
    total_users: int
    total_alerts: int
    resolved_alerts: int
    total_donations: float
    active_rescuers: int
    response_time_avg: float
    success_rate: float
    top_locations: List[Dict[str, Union[str, int, float]]]
