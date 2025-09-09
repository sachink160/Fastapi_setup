"""
Notification service for Twilio, Email, and Push notifications
"""

from typing import List, Optional, Dict, Any
from twilio.rest import Client
from twilio.base.exceptions import TwilioException
import asyncio
from datetime import datetime

from app.config import settings
from app.utils.email import email_service
from app.logger import get_logger

logger = get_logger(__name__)


class NotificationService:
    """Notification service for multiple channels"""
    
    def __init__(self):
        self.twilio_client = None
        if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN:
            self.twilio_client = Client(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN
            )
    
    async def send_sms(
        self,
        phone_number: str,
        message: str,
        from_number: Optional[str] = None
    ) -> bool:
        """Send SMS via Twilio"""
        if not self.twilio_client:
            logger.warning("Twilio not configured, skipping SMS")
            return False
        
        try:
            from_number = from_number or settings.TWILIO_PHONE_NUMBER
            if not from_number:
                logger.error("No Twilio phone number configured")
                return False
            
            message_obj = self.twilio_client.messages.create(
                body=message,
                from_=from_number,
                to=phone_number
            )
            
            logger.info(f"SMS sent to {phone_number}: {message_obj.sid}")
            return True
            
        except TwilioException as e:
            logger.error(f"SMS sending error: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected SMS error: {str(e)}")
            return False
    
    async def send_email_notification(
        self,
        email: str,
        subject: str,
        message: str,
        html_message: Optional[str] = None
    ) -> bool:
        """Send email notification"""
        try:
            return await email_service.send_notification_email(
                email, subject, message
            )
        except Exception as e:
            logger.error(f"Email notification error: {str(e)}")
            return False
    
    async def send_bulk_email(
        self,
        emails: List[str],
        subject: str,
        message: str,
        html_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send bulk email notifications"""
        results = {"success": 0, "failed": 0, "errors": []}
        
        for email in emails:
            try:
                success = await email_service.send_notification_email(
                    email, subject, message, html_message
                )
                if success:
                    results["success"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append(f"Failed to send to {email}")
            except Exception as e:
                results["failed"] += 1
                results["errors"].append(f"Error sending to {email}: {str(e)}")
        
        logger.info(f"Bulk email sent: {results['success']} success, {results['failed']} failed")
        return results
    
    async def send_welcome_notification(
        self,
        email: str,
        name: str,
        phone_number: Optional[str] = None
    ) -> Dict[str, bool]:
        """Send welcome notification via multiple channels"""
        results = {
            "email": False,
            "sms": False
        }
        
        # Send welcome email
        try:
            results["email"] = await email_service.send_welcome_email(email, name)
        except Exception as e:
            logger.error(f"Welcome email error: {str(e)}")
        
        # Send welcome SMS if phone number provided
        if phone_number:
            try:
                sms_message = f"Welcome {name}! Thank you for joining our platform."
                results["sms"] = await self.send_sms(phone_number, sms_message)
            except Exception as e:
                logger.error(f"Welcome SMS error: {str(e)}")
        
        return results
    
    async def send_password_reset_notification(
        self,
        email: str,
        reset_token: str,
        phone_number: Optional[str] = None
    ) -> Dict[str, bool]:
        """Send password reset notification"""
        results = {
            "email": False,
            "sms": False
        }
        
        # Send password reset email
        try:
            results["email"] = await email_service.send_password_reset_email(email, reset_token)
        except Exception as e:
            logger.error(f"Password reset email error: {str(e)}")
        
        # Send password reset SMS if phone number provided
        if phone_number:
            try:
                reset_url = f"https://yourapp.com/reset-password?token={reset_token}"
                sms_message = f"Password reset requested. Click: {reset_url}"
                results["sms"] = await self.send_sms(phone_number, sms_message)
            except Exception as e:
                logger.error(f"Password reset SMS error: {str(e)}")
        
        return results
    
    async def send_subscription_notification(
        self,
        email: str,
        subscription_type: str,
        action: str,
        phone_number: Optional[str] = None
    ) -> Dict[str, bool]:
        """Send subscription-related notification"""
        results = {
            "email": False,
            "sms": False
        }
        
        subject = f"Subscription {action.title()}"
        message = f"Your {subscription_type} subscription has been {action}."
        
        # Send email
        try:
            results["email"] = await email_service.send_notification_email(
                email, subject, message
            )
        except Exception as e:
            logger.error(f"Subscription email error: {str(e)}")
        
        # Send SMS if phone number provided
        if phone_number:
            try:
                sms_message = f"Subscription {action}: {subscription_type}"
                results["sms"] = await self.send_sms(phone_number, sms_message)
            except Exception as e:
                logger.error(f"Subscription SMS error: {str(e)}")
        
        return results
    
    async def send_payment_notification(
        self,
        email: str,
        amount: float,
        currency: str = "USD",
        status: str = "success",
        phone_number: Optional[str] = None
    ) -> Dict[str, bool]:
        """Send payment notification"""
        results = {
            "email": False,
            "sms": False
        }
        
        subject = f"Payment {status.title()}"
        message = f"Payment of {currency} {amount:.2f} has been {status}."
        
        # Send email
        try:
            results["email"] = await email_service.send_notification_email(
                email, subject, message
            )
        except Exception as e:
            logger.error(f"Payment email error: {str(e)}")
        
        # Send SMS if phone number provided
        if phone_number:
            try:
                sms_message = f"Payment {status}: {currency} {amount:.2f}"
                results["sms"] = await self.send_sms(phone_number, sms_message)
            except Exception as e:
                logger.error(f"Payment SMS error: {str(e)}")
        
        return results
    
    async def send_system_alert(
        self,
        admin_emails: List[str],
        alert_type: str,
        message: str,
        severity: str = "medium"
    ) -> Dict[str, Any]:
        """Send system alert to administrators"""
        subject = f"[{severity.upper()}] System Alert: {alert_type}"
        
        results = await self.send_bulk_email(
            admin_emails,
            subject,
            message
        )
        
        logger.info(f"System alert sent: {alert_type} ({severity})")
        return results
    
    async def send_maintenance_notification(
        self,
        user_emails: List[str],
        maintenance_time: str,
        duration: str,
        phone_numbers: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Send maintenance notification to users"""
        subject = "Scheduled Maintenance"
        message = f"System maintenance scheduled for {maintenance_time}. Expected duration: {duration}."
        
        # Send emails
        email_results = await self.send_bulk_email(user_emails, subject, message)
        
        # Send SMS if phone numbers provided
        sms_results = {"success": 0, "failed": 0}
        if phone_numbers:
            sms_message = f"Maintenance: {maintenance_time} ({duration})"
            for phone in phone_numbers:
                try:
                    success = await self.send_sms(phone, sms_message)
                    if success:
                        sms_results["success"] += 1
                    else:
                        sms_results["failed"] += 1
                except Exception as e:
                    sms_results["failed"] += 1
                    logger.error(f"Maintenance SMS error for {phone}: {str(e)}")
        
        return {
            "email": email_results,
            "sms": sms_results
        }


# Create global notification service instance
notification_service = NotificationService()
