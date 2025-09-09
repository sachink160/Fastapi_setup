"""
Background tasks and Celery/RQ tasks
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import SessionLocal
from app.core.file_service import FileService
from app.core.notification import notification_service
from app.core.subscription import SubscriptionService
from app.models.user import User
from app.utils.email import email_service
from app.logger import get_logger

logger = get_logger(__name__)


async def cleanup_old_files_task(days: int = 30):
    """Clean up old files task"""
    try:
        logger.info(f"Starting file cleanup task (older than {days} days)")
        
        db = SessionLocal()
        try:
            file_service = FileService(db)
            deleted_count = await file_service.cleanup_old_files(days)
            logger.info(f"File cleanup completed: {deleted_count} files deleted")
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"File cleanup task failed: {str(e)}")


async def send_reminder_emails_task():
    """Send reminder emails task"""
    try:
        logger.info("Starting reminder emails task")
        
        db = SessionLocal()
        try:
            # Get users who haven't logged in for 7 days
            seven_days_ago = datetime.utcnow() - timedelta(days=7)
            
            inactive_users = db.query(User).filter(
                User.is_active == True,
                User.last_login < seven_days_ago
            ).all()
            
            for user in inactive_users:
                try:
                    await email_service.send_notification_email(
                        user.email,
                        "We miss you!",
                        f"Hi {user.full_name}, we haven't seen you in a while. Come back and check out what's new!",
                        "https://yourapp.com/dashboard"
                    )
                except Exception as e:
                    logger.error(f"Failed to send reminder to {user.email}: {str(e)}")
            
            logger.info(f"Reminder emails sent to {len(inactive_users)} users")
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Reminder emails task failed: {str(e)}")


async def update_subscription_status_task():
    """Update subscription status task"""
    try:
        logger.info("Starting subscription status update task")
        
        db = SessionLocal()
        try:
            subscription_service = SubscriptionService(db)
            
            # Get users with active subscriptions
            users_with_subs = db.query(User).filter(
                User.subscription_id.isnot(None),
                User.subscription_status.in_(["active", "trialing"])
            ).all()
            
            updated_count = 0
            for user in users_with_subs:
                try:
                    subscription = await subscription_service.get_subscription(user)
                    if subscription and subscription.status != user.subscription_status:
                        user.subscription_status = subscription.status
                        user.subscription_updated_at = datetime.utcnow()
                        updated_count += 1
                        
                        # Send notification if subscription changed
                        if subscription.status in ["cancelled", "past_due", "unpaid"]:
                            await notification_service.send_subscription_notification(
                                user.email,
                                "subscription",
                                subscription.status,
                                user.phone_number
                            )
                            
                except Exception as e:
                    logger.error(f"Failed to update subscription for {user.email}: {str(e)}")
            
            db.commit()
            logger.info(f"Subscription status updated for {updated_count} users")
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Subscription status update task failed: {str(e)}")


async def generate_reports_task():
    """Generate weekly reports task"""
    try:
        logger.info("Starting weekly reports generation task")
        
        db = SessionLocal()
        try:
            # Get admin users
            admin_users = db.query(User).filter(User.is_superuser == True).all()
            
            if not admin_users:
                logger.warning("No admin users found for reports")
                return
            
            # Generate basic stats
            total_users = db.query(User).count()
            active_users = db.query(User).filter(User.is_active == True).count()
            new_users_this_week = db.query(User).filter(
                User.created_at >= datetime.utcnow() - timedelta(days=7)
            ).count()
            
            # Send report to admins
            report_content = f"""
            Weekly Report - {datetime.utcnow().strftime('%Y-%m-%d')}
            
            User Statistics:
            - Total Users: {total_users}
            - Active Users: {active_users}
            - New Users This Week: {new_users_this_week}
            
            System Status: Healthy
            """
            
            for admin in admin_users:
                try:
                    await email_service.send_notification_email(
                        admin.email,
                        "Weekly System Report",
                        report_content
                    )
                except Exception as e:
                    logger.error(f"Failed to send report to {admin.email}: {str(e)}")
            
            logger.info("Weekly reports sent to admins")
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Weekly reports task failed: {str(e)}")


async def health_check_task():
    """Health check task"""
    try:
        logger.debug("Running health check task")
        
        db = SessionLocal()
        try:
            # Check database connection
            db.execute(text("SELECT 1"))
            
            # Check cache
            from app.utils.cache import cache_service
            await cache_service.set("health_check", "ok", expire=60)
            
            logger.debug("Health check completed successfully")
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Health check task failed: {str(e)}")


async def send_welcome_emails_task(user_ids: List[str]):
    """Send welcome emails to new users"""
    try:
        logger.info(f"Starting welcome emails task for {len(user_ids)} users")
        
        db = SessionLocal()
        try:
            users = db.query(User).filter(User.id.in_(user_ids)).all()
            
            for user in users:
                try:
                    await email_service.send_welcome_email(user.email, user.full_name)
                except Exception as e:
                    logger.error(f"Failed to send welcome email to {user.email}: {str(e)}")
            
            logger.info(f"Welcome emails sent to {len(users)} users")
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Welcome emails task failed: {str(e)}")


async def send_password_reset_emails_task(emails: List[str], tokens: List[str]):
    """Send password reset emails"""
    try:
        logger.info(f"Starting password reset emails task for {len(emails)} users")
        
        for email, token in zip(emails, tokens):
            try:
                await email_service.send_password_reset_email(email, token)
            except Exception as e:
                logger.error(f"Failed to send password reset email to {email}: {str(e)}")
        
        logger.info(f"Password reset emails sent to {len(emails)} users")
        
    except Exception as e:
        logger.error(f"Password reset emails task failed: {str(e)}")


async def process_file_upload_task(file_path: str, user_id: str):
    """Process file upload (create thumbnails, etc.)"""
    try:
        logger.info(f"Starting file processing task for {file_path}")
        
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.error(f"User {user_id} not found for file processing")
                return
            
            file_service = FileService(db)
            
            # Create thumbnail if it's an image
            await file_service.create_thumbnail(file_path, user)
            
            logger.info(f"File processing completed for {file_path}")
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"File processing task failed: {str(e)}")


async def send_bulk_notification_task(
    user_emails: List[str],
    subject: str,
    message: str,
    notification_type: str = "email"
):
    """Send bulk notifications"""
    try:
        logger.info(f"Starting bulk notification task for {len(user_emails)} users")
        
        if notification_type == "email":
            results = await notification_service.send_bulk_email(
                user_emails, subject, message
            )
        else:
            # Handle other notification types
            results = {"success": 0, "failed": 0}
        
        logger.info(f"Bulk notification completed: {results['success']} success, {results['failed']} failed")
        
    except Exception as e:
        logger.error(f"Bulk notification task failed: {str(e)}")


# Celery task definitions (if using Celery)
try:
    from celery import Celery
    
    celery_app = Celery(
        "fastapi_app",
        broker="redis://localhost:6379/0",
        backend="redis://localhost:6379/0"
    )
    
    @celery_app.task
    def cleanup_old_files_celery(days: int = 30):
        """Celery task for file cleanup"""
        asyncio.run(cleanup_old_files_task(days))
    
    @celery_app.task
    def send_reminder_emails_celery():
        """Celery task for reminder emails"""
        asyncio.run(send_reminder_emails_task())
    
    @celery_app.task
    def update_subscription_status_celery():
        """Celery task for subscription updates"""
        asyncio.run(update_subscription_status_task())
    
    @celery_app.task
    def generate_reports_celery():
        """Celery task for report generation"""
        asyncio.run(generate_reports_task())
    
    @celery_app.task
    def send_welcome_emails_celery(user_ids: List[str]):
        """Celery task for welcome emails"""
        asyncio.run(send_welcome_emails_task(user_ids))
    
    @celery_app.task
    def process_file_upload_celery(file_path: str, user_id: str):
        """Celery task for file processing"""
        asyncio.run(process_file_upload_task(file_path, user_id))
    
except ImportError:
    # Celery not available
    celery_app = None
    logger.warning("Celery not installed, background tasks will use APScheduler only")
