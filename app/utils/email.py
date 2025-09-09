"""
Email notification utilities
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Optional, Dict, Any
from pathlib import Path
import aiofiles
from jinja2 import Template

from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)


class EmailService:
    """Email service for sending notifications"""
    
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_username = settings.SMTP_USERNAME
        self.smtp_password = settings.SMTP_PASSWORD
        self.smtp_use_tls = settings.SMTP_USE_TLS
        
    async def send_email(
        self,
        to_emails: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        from_email: Optional[str] = None
    ) -> bool:
        """Send email to recipients"""
        
        if not self.smtp_host or not self.smtp_username:
            logger.warning("SMTP not configured, skipping email send")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = from_email or self.smtp_username
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = subject
            
            # Add text body
            text_part = MIMEText(body, 'plain', 'utf-8')
            msg.attach(text_part)
            
            # Add HTML body if provided
            if html_body:
                html_part = MIMEText(html_body, 'html', 'utf-8')
                msg.attach(html_part)
            
            # Add attachments if provided
            if attachments:
                for attachment in attachments:
                    self._add_attachment(msg, attachment)
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.smtp_use_tls:
                    server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email sent successfully to {to_emails}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
    
    def _add_attachment(self, msg: MIMEMultipart, attachment: Dict[str, Any]):
        """Add attachment to email message"""
        file_path = attachment.get('file_path')
        filename = attachment.get('filename')
        content_type = attachment.get('content_type', 'application/octet-stream')
        
        if file_path and Path(file_path).exists():
            with open(file_path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename= {filename or Path(file_path).name}'
                )
                msg.attach(part)
    
    async def send_welcome_email(self, email: str, name: str) -> bool:
        """Send welcome email to new user"""
        subject = "Welcome to our platform!"
        body = f"Hello {name},\n\nWelcome to our platform! We're excited to have you on board."
        
        html_body = f"""
        <html>
        <body>
            <h2>Welcome to our platform!</h2>
            <p>Hello {name},</p>
            <p>Welcome to our platform! We're excited to have you on board.</p>
            <p>Best regards,<br>The Team</p>
        </body>
        </html>
        """
        
        return await self.send_email([email], subject, body, html_body)
    
    async def send_password_reset_email(self, email: str, reset_token: str) -> bool:
        """Send password reset email"""
        reset_url = f"https://yourapp.com/reset-password?token={reset_token}"
        
        subject = "Password Reset Request"
        body = f"Click the following link to reset your password: {reset_url}"
        
        html_body = f"""
        <html>
        <body>
            <h2>Password Reset Request</h2>
            <p>Click the following link to reset your password:</p>
            <a href="{reset_url}">Reset Password</a>
            <p>This link will expire in 1 hour.</p>
        </body>
        </html>
        """
        
        return await self.send_email([email], subject, body, html_body)
    
    async def send_email_verification(self, email: str, verification_token: str) -> bool:
        """Send email verification"""
        verification_url = f"https://yourapp.com/verify-email?token={verification_token}"
        
        subject = "Verify Your Email Address"
        body = f"Click the following link to verify your email: {verification_url}"
        
        html_body = f"""
        <html>
        <body>
            <h2>Verify Your Email Address</h2>
            <p>Click the following link to verify your email:</p>
            <a href="{verification_url}">Verify Email</a>
            <p>This link will expire in 24 hours.</p>
        </body>
        </html>
        """
        
        return await self.send_email([email], subject, body, html_body)
    
    async def send_notification_email(
        self,
        email: str,
        title: str,
        message: str,
        action_url: Optional[str] = None
    ) -> bool:
        """Send notification email"""
        subject = title
        body = message
        
        html_body = f"""
        <html>
        <body>
            <h2>{title}</h2>
            <p>{message}</p>
            {f'<a href="{action_url}">Take Action</a>' if action_url else ''}
        </body>
        </html>
        """
        
        return await self.send_email([email], subject, body, html_body)


# Create global email service instance
email_service = EmailService()
