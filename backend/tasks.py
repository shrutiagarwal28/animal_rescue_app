"""
Background Tasks for Animal Rescue Network
Using Celery for async operations like notifications, email, SMS
"""
import os
import logging
from celery import Celery
from datetime import datetime, timedelta
from typing import List, Dict
import asyncio
from utils import send_email, send_sms, send_push_notification, get_email_template, find_nearby_users
from database import users_collection, alerts_collection, notifications_collection

logger = logging.getLogger(__name__)

# Celery configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "animal_rescue_tasks",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['tasks']
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

@celery_app.task(bind=True, retry_backoff=True, max_retries=3)
def send_alert_notifications(self, alert_id: str, alert_data: dict):
    """Send notifications to nearby rescuers when new alert is created"""
    try:
        # Find nearby rescuers within 10km radius
        nearby_rescuers = asyncio.run(find_nearby_rescuers_async(
            alert_data['latitude'],
            alert_data['longitude'],
            radius_km=10
        ))

        if not nearby_rescuers:
            logger.info(f"No nearby rescuers found for alert {alert_id}")
            return {"status": "no_rescuers_found"}

        notification_results = []

        for rescuer in nearby_rescuers:
            # Create notification record
            notification = {
                "user_id": rescuer['_id'],
                "title": "🚨 New Emergency Alert Nearby",
                "message": f"A {alert_data['animal_type']} needs help {rescuer.get('distance', 0):.1f}km away",
                "type": "alert",
                "alert_id": alert_id,
                "is_read": False,
                "created_at": datetime.utcnow(),
                "data": {
                    "alert_id": alert_id,
                    "animal_type": alert_data['animal_type'],
                    "emergency_level": alert_data['emergency_level'],
                    "distance": rescuer.get('distance', 0)
                }
            }

            # Save notification to database
            asyncio.run(save_notification_async(notification))

            # Send email notification
            if rescuer.get('email'):
                email_template = get_email_template('alert_created', **alert_data)
                if email_template:
                    email_sent = asyncio.run(send_email(
                        rescuer['email'],
                        email_template['subject'],
                        email_template['body'],
                        is_html=True
                    ))
                    notification_results.append({"type": "email", "sent": email_sent})

            # Send SMS notification
            if rescuer.get('phone'):
                sms_message = f"🚨 Animal Emergency Alert: {alert_data['animal_type']} needs help {rescuer.get('distance', 0):.1f}km away. Open the app to respond."
                sms_sent = asyncio.run(send_sms(rescuer['phone'], sms_message))
                notification_results.append({"type": "sms", "sent": sms_sent})

            # Send push notification
            if rescuer.get('fcm_token'):
                push_sent = asyncio.run(send_push_notification(
                    rescuer['fcm_token'],
                    "🚨 New Emergency Alert",
                    f"{alert_data['animal_type']} needs help nearby",
                    data=notification["data"]
                ))
                notification_results.append({"type": "push", "sent": push_sent})

        logger.info(f"Sent notifications to {len(nearby_rescuers)} rescuers for alert {alert_id}")
        return {
            "status": "success",
            "rescuers_notified": len(nearby_rescuers),
            "notification_results": notification_results
        }

    except Exception as e:
        logger.error(f"Error sending alert notifications: {str(e)}")
        raise self.retry(exc=e, countdown=60)

@celery_app.task(bind=True, retry_backoff=True, max_retries=3)
def send_alert_assignment_notification(self, alert_id: str, reporter_data: dict, rescuer_data: dict):
    """Notify reporter when rescuer accepts their alert"""
    try:
        # Send email to reporter
        if reporter_data.get('email'):
            email_template = get_email_template('alert_assigned',
                rescuer_name=rescuer_data['name'],
                rescuer_phone=rescuer_data['phone'],
                eta=15  # Default ETA
            )
            if email_template:
                email_sent = asyncio.run(send_email(
                    reporter_data['email'],
                    email_template['subject'],
                    email_template['body'],
                    is_html=True
                ))

        # Send SMS to reporter
        if reporter_data.get('phone'):
            sms_message = f"✅ Good news! {rescuer_data['name']} has accepted your animal rescue alert. They will contact you shortly at {rescuer_data['phone']}."
            sms_sent = asyncio.run(send_sms(reporter_data['phone'], sms_message))

        # Create notification for reporter
        notification = {
            "user_id": reporter_data['_id'],
            "title": "✅ Your Alert Has Been Accepted",
            "message": f"{rescuer_data['name']} is coming to help",
            "type": "assignment",
            "alert_id": alert_id,
            "is_read": False,
            "created_at": datetime.utcnow(),
            "data": {
                "alert_id": alert_id,
                "rescuer_id": rescuer_data['_id'],
                "rescuer_name": rescuer_data['name'],
                "rescuer_phone": rescuer_data['phone']
            }
        }

        asyncio.run(save_notification_async(notification))

        logger.info(f"Sent assignment notification for alert {alert_id}")
        return {"status": "success"}

    except Exception as e:
        logger.error(f"Error sending assignment notification: {str(e)}")
        raise self.retry(exc=e, countdown=60)

@celery_app.task(bind=True, retry_backoff=True, max_retries=3)
def send_donation_confirmation(self, donation_id: str, donor_data: dict, donation_data: dict):
    """Send donation confirmation to donor"""
    try:
        # Send confirmation email
        if donor_data.get('email'):
            subject = "🙏 Thank You for Your Donation"
            body = f"""
            <h2>Thank You for Your Generous Donation!</h2>
            <p>Dear {donor_data['name']},</p>
            <p>Your donation of {donation_data['amount']} {donation_data['currency']} has been successfully processed.</p>
            <p><strong>Donation Details:</strong></p>
            <ul>
                <li>Amount: {donation_data['amount']} {donation_data['currency']}</li>
                <li>Transaction ID: {donation_data['transaction_id']}</li>
                <li>Date: {donation_data['created_at']}</li>
            </ul>
            <p>Your contribution will help save animal lives. Thank you for making a difference!</p>
            <p>With gratitude,<br>Animal Rescue Network Team</p>
            """

            email_sent = asyncio.run(send_email(
                donor_data['email'],
                subject,
                body,
                is_html=True
            ))

        # Create notification for donor
        notification = {
            "user_id": donor_data['_id'],
            "title": "🙏 Donation Confirmed",
            "message": f"Thank you for your donation of {donation_data['amount']} {donation_data['currency']}",
            "type": "donation",
            "is_read": False,
            "created_at": datetime.utcnow(),
            "data": {
                "donation_id": donation_id,
                "amount": donation_data['amount'],
                "currency": donation_data['currency']
            }
        }

        asyncio.run(save_notification_async(notification))

        logger.info(f"Sent donation confirmation for {donation_id}")
        return {"status": "success"}

    except Exception as e:
        logger.error(f"Error sending donation confirmation: {str(e)}")
        raise self.retry(exc=e, countdown=60)

@celery_app.task(bind=True)
def cleanup_old_notifications(self, days_old: int = 30):
    """Clean up old notifications to keep database size manageable"""
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)

        result = asyncio.run(cleanup_notifications_async(cutoff_date))

        logger.info(f"Cleaned up {result['deleted_count']} old notifications")
        return {"status": "success", "deleted_count": result['deleted_count']}

    except Exception as e:
        logger.error(f"Error cleaning up notifications: {str(e)}")
        return {"status": "error", "error": str(e)}

@celery_app.task(bind=True)
def generate_daily_stats_report(self):
    """Generate daily statistics report"""
    try:
        yesterday = datetime.utcnow() - timedelta(days=1)
        start_date = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)

        stats = asyncio.run(get_daily_stats_async(start_date, end_date))

        # Send stats to admin users
        admin_users = asyncio.run(get_admin_users_async())

        for admin in admin_users:
            if admin.get('email'):
                subject = f"📊 Daily Stats Report - {yesterday.strftime('%Y-%m-%d')}"
                body = f"""
                <h2>Daily Statistics Report</h2>
                <p>Date: {yesterday.strftime('%Y-%m-%d')}</p>
                <ul>
                    <li>New Alerts: {stats['new_alerts']}</li>
                    <li>Resolved Alerts: {stats['resolved_alerts']}</li>
                    <li>New Users: {stats['new_users']}</li>
                    <li>Total Donations: ${stats['total_donations']:.2f}</li>
                    <li>Average Response Time: {stats['avg_response_time']:.1f} minutes</li>
                </ul>
                """

                asyncio.run(send_email(admin['email'], subject, body, is_html=True))

        logger.info("Daily stats report generated and sent")
        return {"status": "success", "stats": stats}

    except Exception as e:
        logger.error(f"Error generating daily stats: {str(e)}")
        return {"status": "error", "error": str(e)}

@celery_app.task(bind=True)
def send_reminder_notifications(self):
    """Send reminder notifications for unresolved alerts"""
    try:
        # Find alerts that are open for more than 2 hours
        cutoff_time = datetime.utcnow() - timedelta(hours=2)

        old_alerts = asyncio.run(get_old_unresolved_alerts_async(cutoff_time))

        for alert in old_alerts:
            # Send reminder to nearby rescuers who haven't responded
            send_alert_notifications.delay(alert['_id'], alert)

        logger.info(f"Sent reminder notifications for {len(old_alerts)} old alerts")
        return {"status": "success", "alerts_reminded": len(old_alerts)}

    except Exception as e:
        logger.error(f"Error sending reminder notifications: {str(e)}")
        return {"status": "error", "error": str(e)}

# Async helper functions (these would typically use your database connections)
async def find_nearby_rescuers_async(lat: float, lon: float, radius_km: float):
    """Find nearby rescuers asynchronously"""
    # Query rescuers within radius
    pipeline = [
        {
            "$geoNear": {
                "near": {"type": "Point", "coordinates": [lon, lat]},
                "distanceField": "distance",
                "maxDistance": radius_km * 1000,  # Convert to meters
                "spherical": True,
                "query": {"role": "rescuer", "is_active": True}
            }
        }
    ]

    rescuers = []
    async for rescuer in users_collection.aggregate(pipeline):
        rescuer['distance'] = rescuer['distance'] / 1000  # Convert back to km
        rescuers.append(rescuer)

    return rescuers

async def save_notification_async(notification: dict):
    """Save notification to database"""
    await notifications_collection.insert_one(notification)

async def cleanup_notifications_async(cutoff_date: datetime):
    """Clean up old notifications"""
    result = await notifications_collection.delete_many({
        "created_at": {"$lt": cutoff_date},
        "is_read": True
    })
    return {"deleted_count": result.deleted_count}

async def get_daily_stats_async(start_date: datetime, end_date: datetime):
    """Get daily statistics"""
    stats = {
        "new_alerts": await alerts_collection.count_documents({
            "created_at": {"$gte": start_date, "$lte": end_date}
        }),
        "resolved_alerts": await alerts_collection.count_documents({
            "resolved_at": {"$gte": start_date, "$lte": end_date}
        }),
        "new_users": await users_collection.count_documents({
            "created_at": {"$gte": start_date, "$lte": end_date}
        }),
        "total_donations": 0.0,  # Would calculate from donations collection
        "avg_response_time": 0.0  # Would calculate from alert response times
    }
    return stats

async def get_admin_users_async():
    """Get admin users for reports"""
    admins = []
    async for admin in users_collection.find({"role": "admin"}):
        admins.append(admin)
    return admins

async def get_old_unresolved_alerts_async(cutoff_time: datetime):
    """Get old unresolved alerts"""
    alerts = []
    async for alert in alerts_collection.find({
        "status": "open",
        "created_at": {"$lt": cutoff_time}
    }):
        alerts.append(alert)
    return alerts

# Periodic tasks setup
from celery.schedules import crontab

celery_app.conf.beat_schedule = {
    'cleanup-old-notifications': {
        'task': 'tasks.cleanup_old_notifications',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
        'args': (30,)  # Clean notifications older than 30 days
    },
    'daily-stats-report': {
        'task': 'tasks.generate_daily_stats_report',
        'schedule': crontab(hour=8, minute=0),  # Daily at 8 AM
    },
    'reminder-notifications': {
        'task': 'tasks.send_reminder_notifications',
        'schedule': crontab(minute='*/30'),  # Every 30 minutes
    },
}
