"""
Utility Functions for Animal Rescue Network
Authentication, notifications, geolocation, and other helpers
"""
import os
import jwt
import bcrypt
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import requests
import math
from geopy.distance import geodesic
import logging

logger = logging.getLogger(__name__)

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# Email configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

# Twilio configuration
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")

# Firebase configuration
FIREBASE_SERVER_KEY = os.getenv("FIREBASE_SERVER_KEY")

# Google Maps API
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

# Password utilities
def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# JWT utilities
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> Optional[dict]:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        return None
    except jwt.JWTError as e:
        logger.warning(f"JWT Error: {str(e)}")
        return None

# Geolocation utilities
def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in kilometers"""
    point1 = (lat1, lon1)
    point2 = (lat2, lon2)
    return geodesic(point1, point2).kilometers

def find_nearby_users(center_lat: float, center_lon: float, radius_km: float, users: List[dict]) -> List[dict]:
    """Find users within specified radius"""
    nearby_users = []
    for user in users:
        if user.get('latitude') and user.get('longitude'):
            distance = calculate_distance(center_lat, center_lon, user['latitude'], user['longitude'])
            if distance <= radius_km:
                user['distance'] = round(distance, 2)
                nearby_users.append(user)

    # Sort by distance
    nearby_users.sort(key=lambda x: x['distance'])
    return nearby_users

def get_address_from_coordinates(lat: float, lon: float) -> Optional[str]:
    """Get address from latitude and longitude using Google Maps API"""
    if not GOOGLE_MAPS_API_KEY:
        return None

    try:
        url = f"https://maps.googleapis.com/maps/api/geocode/json"
        params = {
            'latlng': f"{lat},{lon}",
            'key': GOOGLE_MAPS_API_KEY
        }
        response = requests.get(url, params=params)
        data = response.json()

        if data['status'] == 'OK' and data['results']:
            return data['results'][0]['formatted_address']

    except Exception as e:
        logger.error(f"Geocoding error: {str(e)}")

    return None

# Notification utilities
async def send_email(to_email: str, subject: str, body: str, is_html: bool = False) -> bool:
    """Send email notification"""
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        logger.warning("Email credentials not configured")
        return False

    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USERNAME
        msg['To'] = to_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'html' if is_html else 'plain'))

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        text = msg.as_string()
        server.sendmail(SMTP_USERNAME, to_email, text)
        server.quit()

        logger.info(f"Email sent successfully to {to_email}")
        return True

    except Exception as e:
        logger.error(f"Email sending failed: {str(e)}")
        return False

async def send_sms(to_phone: str, message: str) -> bool:
    """Send SMS notification using Twilio"""
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.warning("Twilio credentials not configured")
        return False

    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        message = client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=to_phone
        )

        logger.info(f"SMS sent successfully to {to_phone}")
        return True

    except Exception as e:
        logger.error(f"SMS sending failed: {str(e)}")
        return False

async def send_push_notification(fcm_token: str, title: str, body: str, data: dict = None) -> bool:
    """Send push notification using Firebase Cloud Messaging"""
    if not FIREBASE_SERVER_KEY:
        logger.warning("Firebase server key not configured")
        return False

    try:
        url = "https://fcm.googleapis.com/fcm/send"
        headers = {
            "Authorization": f"key={FIREBASE_SERVER_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "to": fcm_token,
            "notification": {
                "title": title,
                "body": body
            }
        }

        if data:
            payload["data"] = data

        response = requests.post(url, json=payload, headers=headers)

        if response.status_code == 200:
            logger.info(f"Push notification sent successfully")
            return True
        else:
            logger.error(f"Push notification failed: {response.text}")
            return False

    except Exception as e:
        logger.error(f"Push notification error: {str(e)}")
        return False

# File upload utilities
def validate_image(file_data: bytes) -> bool:
    """Validate if uploaded file is a valid image"""
    # Check file signature for common image formats
    image_signatures = {
        b'\xff\xd8\xff': 'JPEG',
        b'\x89\x50\x4e\x47\x0d\x0a\x1a\x0a': 'PNG',
        b'\x47\x49\x46\x38': 'GIF',
        b'\x52\x49\x46\x46': 'WEBP'
    }

    for signature in image_signatures:
        if file_data.startswith(signature):
            return True

    return False

def generate_filename(original_filename: str, user_id: str) -> str:
    """Generate unique filename for uploaded files"""
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    extension = original_filename.split('.')[-1] if '.' in original_filename else 'jpg'
    return f"{user_id}_{timestamp}.{extension}"

# Analytics utilities
def calculate_response_time(created_at: datetime, responded_at: datetime) -> float:
    """Calculate response time in minutes"""
    delta = responded_at - created_at
    return delta.total_seconds() / 60

def calculate_success_rate(total_alerts: int, resolved_alerts: int) -> float:
    """Calculate success rate percentage"""
    if total_alerts == 0:
        return 0.0
    return (resolved_alerts / total_alerts) * 100

# Data validation utilities
def validate_phone_number(phone: str) -> bool:
    """Basic phone number validation"""
    import re
    pattern = r'^[\+]?[0-9\s\-\(\)]{10,15}$'
    return bool(re.match(pattern, phone))

def validate_coordinates(lat: float, lon: float) -> bool:
    """Validate latitude and longitude"""
    return -90 <= lat <= 90 and -180 <= lon <= 180

# Emergency level scoring
def calculate_emergency_score(animal_type: str, condition: str, description: str) -> int:
    """Calculate emergency priority score (1-10)"""
    score = 5  # Base score

    # Animal type weights
    animal_weights = {
        'dog': 1,
        'cat': 1,
        'cow': 2,
        'bird': 0,
        'other': 1
    }

    # Condition weights
    critical_keywords = ['bleeding', 'accident', 'hit', 'dying', 'unconscious', 'severe']
    urgent_keywords = ['injured', 'sick', 'pain', 'limping', 'wound']

    description_lower = description.lower()
    condition_lower = condition.lower()

    # Check for critical conditions
    if any(keyword in description_lower or keyword in condition_lower for keyword in critical_keywords):
        score += 4
    elif any(keyword in description_lower or keyword in condition_lower for keyword in urgent_keywords):
        score += 2

    # Add animal type weight
    score += animal_weights.get(animal_type.lower(), 1)

    # Ensure score is within bounds
    return min(max(score, 1), 10)

# Notification templates
EMAIL_TEMPLATES = {
    'alert_created': {
        'subject': '🚨 New Animal Emergency Alert',
        'body': '''
        <h2>New Animal Emergency Alert</h2>
        <p>A new emergency has been reported that needs immediate attention:</p>
        <ul>
            <li><strong>Animal:</strong> {animal_type}</li>
            <li><strong>Condition:</strong> {condition}</li>
            <li><strong>Location:</strong> {location}</li>
            <li><strong>Emergency Level:</strong> {emergency_level}</li>
        </ul>
        <p><strong>Description:</strong> {description}</p>
        <p>Please respond as soon as possible to help save this animal.</p>
        <p><a href="{app_url}/alerts/{alert_id}">View Alert Details</a></p>
        '''
    },
    'alert_assigned': {
        'subject': '✅ Your Alert Has Been Accepted',
        'body': '''
        <h2>Your Alert Has Been Accepted</h2>
        <p>Good news! A rescuer has accepted your animal emergency alert:</p>
        <ul>
            <li><strong>Rescuer:</strong> {rescuer_name}</li>
            <li><strong>Contact:</strong> {rescuer_phone}</li>
            <li><strong>ETA:</strong> {eta} minutes</li>
        </ul>
        <p>The rescuer will contact you shortly. Please stay near the animal if it's safe to do so.</p>
        '''
    }
}

def get_email_template(template_name: str, **kwargs) -> dict:
    """Get formatted email template"""
    template = EMAIL_TEMPLATES.get(template_name)
    if not template:
        return None

    return {
        'subject': template['subject'].format(**kwargs),
        'body': template['body'].format(**kwargs)
    }
