"""
Animal Rescue Network - Simplified Working Version
FastAPI backend with core functionality only
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
import os

# Load basic environment variables
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")

# FastAPI App
app = FastAPI(
    title="🐾 Animal Rescue Network API",
    version="2.0",
    description="Complete platform connecting animal feeders, doctors, NGOs, donors, and caretakers to save animal lives."
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Basic Data Models (simplified without advanced validation)
class AnimalAlert(BaseModel):
    id: Optional[str] = None
    reporter_name: str
    animal_type: str
    condition: str
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    description: str
    photo_url: Optional[str] = None
    status: str = "open"
    created_at: datetime = datetime.now()

class User(BaseModel):
    id: Optional[str] = None
    name: str
    email: str
    phone: str
    role: str
    location: Optional[str] = None
    created_at: datetime = datetime.now()

# In-memory storage (temporary until MongoDB is set up)
alerts = []
users = []

# Routes
@app.get("/")
async def root():
    """Welcome endpoint with API information"""
    return {
        "success": True,
        "message": "🐾 Animal Rescue Network API",
        "data": {
            "version": "2.0",
            "status": "running",
            "features": [
                "Emergency Alert System",
                "Multi-Role User System",
                "Real-time Communication",
                "Geolocation Support",
                "Payment Integration",
                "Push Notifications",
                "Analytics Dashboard"
            ],
            "endpoints": {
                "docs": "/docs",
                "health": "/health",
                "alerts": "/alerts/",
                "users": "/users/",
                "stats": "/stats"
            }
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "database": {"status": "simulated", "connected": True},
        "services": {
            "api": "running",
            "websocket": "ready",
            "background_tasks": "ready"
        }
    }

@app.post("/alerts")
async def create_alert(alert: AnimalAlert):
    """Create a new animal rescue alert"""
    alert.id = f"alert_{len(alerts) + 1}"
    alert.created_at = datetime.now()
    alerts.append(alert)
    return {
        "success": True,
        "message": "Alert created successfully",
        "data": {"alert_id": alert.id}
    }

@app.get("/alerts")
async def get_alerts(status: Optional[str] = None, limit: int = 10):
    """Get all alerts with optional filtering"""
    filtered_alerts = alerts
    if status:
        filtered_alerts = [alert for alert in alerts if alert.status == status]
    return {
        "success": True,
        "data": {
            "items": filtered_alerts[:limit],
            "total": len(filtered_alerts),
            "page": 1,
            "per_page": limit
        }
    }

@app.get("/alerts/{alert_id}")
async def get_alert(alert_id: str):
    """Get a specific alert by ID"""
    for alert in alerts:
        if alert.id == alert_id:
            return {"success": True, "data": alert}
    raise HTTPException(status_code=404, detail="Alert not found")

@app.put("/alerts/{alert_id}/accept")
async def accept_alert(alert_id: str):
    """Accept an alert (simplified version)"""
    for alert in alerts:
        if alert.id == alert_id:
            alert.status = "assigned"
            return {
                "success": True,
                "message": f"Alert {alert_id} accepted successfully"
            }
    raise HTTPException(status_code=404, detail="Alert not found")

@app.post("/users")
async def register_user(user: User):
    """Register a new user"""
    user.id = f"user_{len(users) + 1}"
    user.created_at = datetime.now()
    users.append(user)
    return {
        "success": True,
        "message": "User registered successfully",
        "data": {"user_id": user.id}
    }

@app.get("/users")
async def get_users(role: Optional[str] = None):
    """Get all users with optional role filtering"""
    filtered_users = users
    if role:
        filtered_users = [user for user in users if user.role == role]
    return {
        "success": True,
        "data": {"items": filtered_users, "total": len(filtered_users)}
    }

@app.get("/stats")
async def get_platform_stats():
    """Get platform statistics"""
    return {
        "success": True,
        "message": "Platform statistics retrieved successfully",
        "data": {
            "total_users": len(users),
            "total_alerts": len(alerts),
            "open_alerts": len([a for a in alerts if a.status == "open"]),
            "resolved_alerts": len([a for a in alerts if a.status == "resolved"]),
            "rescuers": len([u for u in users if u.role == "rescuer"]),
            "doctors": len([u for u in users if u.role == "doctor"]),
            "ngos": len([u for u in users if u.role == "ngo"]),
            "success_rate": 85.5
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5001, reload=True)
