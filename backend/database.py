"""
Database Configuration and Setup for Animal Rescue Network
MongoDB with proper indexing for performance
"""
import os
import pymongo
from pymongo import MongoClient
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Database Configuration
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
DATABASE_NAME = os.getenv("DATABASE_NAME", "animal_rescue_network")

# Synchronous MongoDB client (for initialization)
sync_client = MongoClient(MONGO_URL)
sync_db = sync_client[DATABASE_NAME]

# Asynchronous MongoDB client (for FastAPI)
async_client = AsyncIOMotorClient(MONGO_URL)
async_db = async_client[DATABASE_NAME]

# Collections
users_collection = async_db.users
alerts_collection = async_db.alerts
donations_collection = async_db.donations
notifications_collection = async_db.notifications
reviews_collection = async_db.reviews
chat_rooms_collection = async_db.chat_rooms
messages_collection = async_db.messages

async def create_indexes():
    """Create database indexes for better performance"""
    try:
        # Users collection indexes
        await users_collection.create_index("email", unique=True)
        await users_collection.create_index("phone", unique=True)
        await users_collection.create_index("role")
        await users_collection.create_index([("latitude", pymongo.ASCENDING), ("longitude", pymongo.ASCENDING)])
        await users_collection.create_index("is_active")

        # Alerts collection indexes
        await alerts_collection.create_index([("latitude", pymongo.ASCENDING), ("longitude", pymongo.ASCENDING)])
        await alerts_collection.create_index("status")
        await alerts_collection.create_index("emergency_level")
        await alerts_collection.create_index("animal_type")
        await alerts_collection.create_index("reporter_id")
        await alerts_collection.create_index("assigned_rescuer_id")
        await alerts_collection.create_index("created_at")
        await alerts_collection.create_index([("location", "text"), ("description", "text")])

        # Geospatial index for location-based queries
        await alerts_collection.create_index([("latitude", pymongo.GEO2D), ("longitude", pymongo.GEO2D)])
        await users_collection.create_index([("latitude", pymongo.GEO2D), ("longitude", pymongo.GEO2D)])

        # Donations collection indexes
        await donations_collection.create_index("donor_id")
        await donations_collection.create_index("alert_id")
        await donations_collection.create_index("status")
        await donations_collection.create_index("created_at")

        # Notifications collection indexes
        await notifications_collection.create_index("user_id")
        await notifications_collection.create_index("is_read")
        await notifications_collection.create_index("created_at")
        await notifications_collection.create_index("type")

        # Reviews collection indexes
        await reviews_collection.create_index("reviewed_user_id")
        await reviews_collection.create_index("alert_id")
        await reviews_collection.create_index("created_at")

        # Chat and messages indexes
        await chat_rooms_collection.create_index("alert_id")
        await chat_rooms_collection.create_index("participants")
        await messages_collection.create_index("alert_id")
        await messages_collection.create_index("sender_id")
        await messages_collection.create_index("timestamp")

        logger.info("Database indexes created successfully")

    except Exception as e:
        logger.error(f"Error creating indexes: {str(e)}")

async def init_database():
    """Initialize database with default data and indexes"""
    try:
        await create_indexes()

        # Create default admin user if not exists
        admin_exists = await users_collection.find_one({"email": "admin@animalrescue.com"})
        if not admin_exists:
            from utils import hash_password
            admin_user = {
                "_id": "admin_001",
                "name": "Admin User",
                "email": "admin@animalrescue.com",
                "phone": "+1234567890",
                "role": "admin",
                "password_hash": hash_password("admin123"),
                "is_verified": True,
                "is_active": True,
                "created_at": datetime.utcnow(),
                "alerts_reported": 0,
                "alerts_resolved": 0,
                "total_donations": 0.0,
                "rating": 0.0,
                "reviews_count": 0
            }
            await users_collection.insert_one(admin_user)
            logger.info("Default admin user created")

        logger.info("Database initialization completed")

    except Exception as e:
        logger.error(f"Database initialization error: {str(e)}")

# Database connection management
async def connect_to_mongo():
    """Connect to MongoDB"""
    try:
        # Test the connection
        await async_client.admin.command('ping')
        logger.info("Connected to MongoDB successfully")
        await init_database()
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {str(e)}")
        raise

async def close_mongo_connection():
    """Close MongoDB connection"""
    async_client.close()
    logger.info("MongoDB connection closed")

# Helper functions for database operations
async def get_next_sequence_value(sequence_name: str) -> int:
    """Generate sequential IDs for collections"""
    counter = await async_db.counters.find_one_and_update(
        {"_id": sequence_name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=pymongo.ReturnDocument.AFTER
    )
    return counter["seq"]

async def create_unique_id(prefix: str) -> str:
    """Create unique ID with prefix"""
    sequence = await get_next_sequence_value(prefix)
    return f"{prefix}_{sequence:06d}"

# Database health check
async def check_database_health() -> dict:
    """Check database connection and status"""
    try:
        # Test connection
        await async_client.admin.command('ping')

        # Get database stats
        stats = await async_db.command("dbstats")

        # Count documents in main collections
        users_count = await users_collection.count_documents({})
        alerts_count = await alerts_collection.count_documents({})
        donations_count = await donations_collection.count_documents({})

        return {
            "status": "healthy",
            "connected": True,
            "database_size": stats.get("dataSize", 0),
            "collections": {
                "users": users_count,
                "alerts": alerts_count,
                "donations": donations_count
            },
            "timestamp": datetime.utcnow()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "connected": False,
            "error": str(e),
            "timestamp": datetime.utcnow()
        }
