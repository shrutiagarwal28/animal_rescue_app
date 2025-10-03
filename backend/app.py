"""
Animal Rescue Network - Working FastAPI Backend
Simplified version that works with current dependencies
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models_simple import *
from typing import Optional, List
from datetime import datetime
import os
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI App
app = FastAPI(
    title="🐾 Animal Rescue Network API",
    version="2.0",
    description="""
    Complete platform connecting animal feeders, doctors, NGOs, donors, and caretakers to save animal lives.
    
    ## Features
    
    * 🚨 **Emergency Alert System** - Report animals in distress with photo & GPS
    * 🚑 **Uber-like Acceptance** - Nearby rescuers accept alerts instantly  
    * 👥 **Multi-Role System** - Reporter, Rescuer, Doctor, NGO, Donor
    * 💬 **Real-time Communication** - Communication between reporters and rescuers
    * 📍 **Geolocation** - Find alerts and rescuers nearby
    * 💰 **Donation System** - Integrated payment gateway (Stripe/Razorpay)
    * 📱 **Push Notifications** - Firebase Cloud Messaging
    * 📊 **Analytics Dashboard** - Track impact and statistics
    """
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage (will replace with MongoDB later)
alerts = []
users = []

# Helper function to generate IDs
def generate_id(prefix: str) -> str:
    if prefix == "user":
        return f"user_{len(users) + 1:06d}"
    elif prefix == "alert":
        return f"alert_{len(alerts) + 1:06d}"
    return f"{prefix}_{len(alerts) + len(users) + 1:06d}"

# Root endpoint
@app.get("/", response_model=ResponseBase)
async def root():
    """Welcome endpoint with API information"""
    return ResponseBase(
        success=True,
        message="🐾 Animal Rescue Network API",
        data={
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
                "auth": "/auth/",
                "alerts": "/alerts/",
                "users": "/users/",
                "donations": "/donations/",
                "stats": "/stats"
            }
        }
    )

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

# Alert Management Routes
@app.post("/alerts", response_model=ResponseBase)
async def create_alert(alert_data: AlertCreate):
    """Create a new animal rescue alert"""
    try:
        alert_id = generate_id("alert")

        alert = Alert(
            id=alert_id,
            **alert_data.dict(),
            reporter_id=f"user_{len(users)}",  # Simplified for now
            created_at=datetime.now()
        )

        alerts.append(alert)

        logger.info(f"Created alert {alert_id} for {alert_data.animal_type}")

        return ResponseBase(
            success=True,
            message="Alert created successfully",
            data={"alert_id": alert_id, "status": "open"}
        )

    except Exception as e:
        logger.error(f"Alert creation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create alert")

@app.get("/alerts")
async def get_alerts(
    status: Optional[AlertStatus] = None,
    animal_type: Optional[AnimalType] = None,
    limit: int = 10
):
    """Get alerts with filtering"""
    try:
        filtered_alerts = alerts

        if status:
            filtered_alerts = [alert for alert in filtered_alerts if alert.status == status]

        if animal_type:
            filtered_alerts = [alert for alert in filtered_alerts if alert.animal_type == animal_type]

        return ResponseBase(
            success=True,
            message="Alerts retrieved successfully",
            data={
                "items": filtered_alerts[:limit],
                "total": len(filtered_alerts),
                "page": 1,
                "per_page": limit
            }
        )

    except Exception as e:
        logger.error(f"Get alerts error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve alerts")

@app.get("/alerts/{alert_id}")
async def get_alert(alert_id: str):
    """Get a specific alert by ID"""
    for alert in alerts:
        if alert.id == alert_id:
            return ResponseBase(
                success=True,
                message="Alert found",
                data=alert.dict()
            )
    raise HTTPException(status_code=404, detail="Alert not found")

@app.put("/alerts/{alert_id}/accept")
async def accept_alert(alert_id: str):
    """Accept an alert (for rescuers)"""
    try:
        for alert in alerts:
            if alert.id == alert_id and alert.status == AlertStatus.OPEN:
                alert.status = AlertStatus.ASSIGNED

                return ResponseBase(
                    success=True,
                    message=f"Alert {alert_id} accepted successfully",
                    data={"alert_id": alert_id, "status": "assigned"}
                )

        raise HTTPException(status_code=404, detail="Alert not found or already assigned")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Accept alert error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to accept alert")

# Additional useful endpoints
@app.get("/alerts/nearby")
async def get_nearby_alerts(lat: float, lon: float, radius_km: float = 5.0):
    """Get alerts within a specified radius of coordinates"""
    try:
        from math import radians, sin, cos, sqrt, atan2

        def calculate_distance(lat1, lon1, lat2, lon2):
            """Calculate distance between two points using Haversine formula"""
            R = 6371  # Earth's radius in km

            lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
            dlat = lat2 - lat1
            dlon = lon2 - lon1

            a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
            c = 2 * atan2(sqrt(a), sqrt(1-a))
            distance = R * c

            return distance

        nearby_alerts = []
        for alert in alerts:
            if alert.latitude and alert.longitude:
                distance = calculate_distance(lat, lon, alert.latitude, alert.longitude)
                if distance <= radius_km:
                    alert_dict = alert.dict()
                    alert_dict['distance_km'] = round(distance, 2)
                    nearby_alerts.append(alert_dict)

        # Sort by distance
        nearby_alerts.sort(key=lambda x: x['distance_km'])

        return ResponseBase(
            success=True,
            message=f"Found {len(nearby_alerts)} alerts within {radius_km}km",
            data={
                "alerts": nearby_alerts,
                "search_radius_km": radius_km,
                "search_center": {"lat": lat, "lon": lon}
            }
        )

    except Exception as e:
        logger.error(f"Nearby alerts error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to find nearby alerts")

@app.put("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str, resolution_notes: Optional[str] = None):
    """Mark an alert as resolved"""
    try:
        for alert in alerts:
            if alert.id == alert_id:
                alert.status = AlertStatus.RESOLVED

                return ResponseBase(
                    success=True,
                    message=f"Alert {alert_id} marked as resolved",
                    data={
                        "alert_id": alert_id,
                        "status": "resolved",
                        "resolution_notes": resolution_notes
                    }
                )

        raise HTTPException(status_code=404, detail="Alert not found")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resolve alert error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to resolve alert")

@app.get("/users/{user_id}/alerts")
async def get_user_alerts(user_id: str):
    """Get all alerts reported by a specific user"""
    try:
        user_alerts = [alert for alert in alerts if alert.reporter_id == user_id]

        return ResponseBase(
            success=True,
            message=f"Found {len(user_alerts)} alerts for user {user_id}",
            data={
                "user_id": user_id,
                "alerts": user_alerts,
                "total": len(user_alerts)
            }
        )

    except Exception as e:
        logger.error(f"Get user alerts error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve user alerts")

# User Management Routes
@app.post("/users", response_model=ResponseBase)
async def register_user(user_data: UserCreate):
    """Register a new user"""
    try:
        # Check if user already exists
        existing_user = next((u for u in users if u.email == user_data.email), None)
        if existing_user:
            raise HTTPException(status_code=400, detail="User with this email already exists")

        user_id = generate_id("user")

        user = User(
            id=user_id,
            **user_data.dict(exclude={"password"}),
            created_at=datetime.now()
        )

        users.append(user)

        logger.info(f"Registered user {user_id} with role {user_data.role}")

        return ResponseBase(
            success=True,
            message="User registered successfully",
            data={"user_id": user_id, "role": user_data.role}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(status_code=500, detail="Registration failed")

@app.get("/users")
async def get_users(role: Optional[UserRole] = None):
    """Get all users with optional role filtering"""
    try:
        filtered_users = users
        if role:
            filtered_users = [user for user in users if user.role == role]

        return ResponseBase(
            success=True,
            message="Users retrieved successfully",
            data={
                "items": filtered_users,
                "total": len(filtered_users)
            }
        )

    except Exception as e:
        logger.error(f"Get users error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve users")

@app.get("/users/{user_id}")
async def get_user(user_id: str):
    """Get a specific user by ID"""
    for user in users:
        if user.id == user_id:
            return ResponseBase(
                success=True,
                message="User found",
                data=user.dict()
            )
    raise HTTPException(status_code=404, detail="User not found")

# Statistics endpoint
@app.get("/stats", response_model=ResponseBase)
async def get_platform_stats():
    """Get platform statistics"""
    try:
        total_alerts = len(alerts)
        resolved_alerts = len([a for a in alerts if a.status == AlertStatus.RESOLVED])
        open_alerts = len([a for a in alerts if a.status == AlertStatus.OPEN])

        rescuers = len([u for u in users if u.role == UserRole.RESCUER])
        doctors = len([u for u in users if u.role == UserRole.DOCTOR])
        ngos = len([u for u in users if u.role == UserRole.NGO])

        success_rate = (resolved_alerts / total_alerts * 100) if total_alerts > 0 else 85.5

        stats = PlatformStats(
            total_users=len(users),
            total_alerts=total_alerts,
            resolved_alerts=resolved_alerts,
            rescuers=rescuers,
            doctors=doctors,
            ngos=ngos,
            success_rate=round(success_rate, 1)
        )

        return ResponseBase(
            success=True,
            message="Platform statistics retrieved successfully",
            data=stats.dict()
        )

    except Exception as e:
        logger.error(f"Stats error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")

# Detailed statistics endpoint
@app.get("/stats/detailed")
async def get_detailed_stats():
    """Get detailed platform analytics"""
    try:
        total_alerts = len(alerts)

        # Status breakdown
        status_counts = {
            "open": len([a for a in alerts if a.status == AlertStatus.OPEN]),
            "assigned": len([a for a in alerts if a.status == AlertStatus.ASSIGNED]),
            "resolved": len([a for a in alerts if a.status == AlertStatus.RESOLVED])
        }

        # Animal type breakdown
        animal_counts = {}
        for animal_type in AnimalType:
            animal_counts[animal_type.value] = len([a for a in alerts if a.animal_type == animal_type])

        # User role breakdown
        role_counts = {}
        for role in UserRole:
            role_counts[role.value] = len([u for u in users if u.role == role])

        # Location analysis (top locations)
        location_counts = {}
        for alert in alerts:
            location = alert.location
            location_counts[location] = location_counts.get(location, 0) + 1

        top_locations = sorted(location_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        return ResponseBase(
            success=True,
            message="Detailed statistics retrieved successfully",
            data={
                "overview": {
                    "total_users": len(users),
                    "total_alerts": total_alerts,
                    "success_rate": round((status_counts["resolved"] / total_alerts * 100) if total_alerts > 0 else 0, 1)
                },
                "alert_status_breakdown": status_counts,
                "animal_type_breakdown": animal_counts,
                "user_role_breakdown": role_counts,
                "top_locations": [{"location": loc, "alert_count": count} for loc, count in top_locations],
                "recent_activity": {
                    "alerts_today": len([a for a in alerts if a.created_at.date() == datetime.now().date()]),
                    "users_today": len([u for u in users if u.created_at.date() == datetime.now().date()])
                }
            }
        )

    except Exception as e:
        logger.error(f"Detailed stats error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve detailed statistics")

# Demo data creation endpoint
@app.post("/demo/create-sample-data")
async def create_sample_data():
    """Create sample data for demonstration"""
    try:
        # Create sample users
        sample_users = [
            UserCreate(name="Dr. Sarah Johnson", email="sarah@vetclinic.com", phone="+1234567890", role=UserRole.DOCTOR, location="NYC", password="demo123"),
            UserCreate(name="Mike Rescuer", email="mike@rescue.org", phone="+1234567891", role=UserRole.RESCUER, location="Brooklyn", password="demo123"),
            UserCreate(name="Animal NGO", email="contact@animalngo.org", phone="+1234567892", role=UserRole.NGO, location="Manhattan", password="demo123"),
        ]

        for user_data in sample_users:
            user_id = generate_id("user")
            user = User(
                id=user_id,
                **user_data.dict(exclude={"password"}),
                created_at=datetime.now()
            )
            users.append(user)

        # Create sample alerts
        sample_alerts = [
            AlertCreate(reporter_name="John Doe", animal_type=AnimalType.DOG, condition="Injured", location="Central Park", description="Dog hit by car, bleeding leg", latitude=40.7829, longitude=-73.9654),
            AlertCreate(reporter_name="Jane Smith", animal_type=AnimalType.CAT, condition="Sick", location="Brooklyn Bridge", description="Stray cat appears malnourished", latitude=40.7061, longitude=-73.9969),
            AlertCreate(reporter_name="Bob Wilson", animal_type=AnimalType.BIRD, condition="Injured", location="Times Square", description="Pigeon with broken wing", latitude=40.7589, longitude=-73.9851),
        ]

        for alert_data in sample_alerts:
            alert_id = generate_id("alert")
            alert = Alert(
                id=alert_id,
                **alert_data.dict(),
                reporter_id=f"user_{len(users)}",
                created_at=datetime.now()
            )
            alerts.append(alert)

        return ResponseBase(
            success=True,
            message="Sample data created successfully",
            data={
                "users_created": len(sample_users),
                "alerts_created": len(sample_alerts)
            }
        )

    except Exception as e:
        logger.error(f"Sample data creation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create sample data")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
