"""
Subscription and payment service
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import stripe

from app.database import get_db
from app.models.user import User
from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)

# Configure Stripe
if settings.STRIPE_SECRET_KEY:
    stripe.api_key = settings.STRIPE_SECRET_KEY


class SubscriptionService:
    """Subscription and payment service"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def create_customer(self, user: User, payment_method_id: Optional[str] = None) -> Dict[str, Any]:
        """Create Stripe customer"""
        try:
            customer_data = {
                "email": user.email,
                "name": user.full_name,
                "metadata": {
                    "user_id": str(user.id)
                }
            }
            
            if payment_method_id:
                customer_data["payment_method"] = payment_method_id
                customer_data["invoice_settings"] = {
                    "default_payment_method": payment_method_id
                }
            
            customer = stripe.Customer.create(**customer_data)
            
            # Update user with Stripe customer ID
            user.stripe_customer_id = customer.id
            self.db.commit()
            
            logger.info(f"Stripe customer created for user: {user.email}")
            return customer
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe customer creation error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payment setup failed: {str(e)}"
            )
    
    async def create_subscription(
        self,
        user: User,
        price_id: str,
        payment_method_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create subscription for user"""
        try:
            # Get or create customer
            if not user.stripe_customer_id:
                await self.create_customer(user, payment_method_id)
            
            subscription_data = {
                "customer": user.stripe_customer_id,
                "items": [{"price": price_id}],
                "payment_behavior": "default_incomplete",
                "payment_settings": {"save_default_payment_method": "on_subscription"},
                "expand": ["latest_invoice.payment_intent"]
            }
            
            subscription = stripe.Subscription.create(**subscription_data)
            
            # Update user subscription status
            user.subscription_id = subscription.id
            user.subscription_status = subscription.status
            user.subscription_created_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Subscription created for user: {user.email}")
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription creation error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Subscription creation failed: {str(e)}"
            )
    
    async def cancel_subscription(self, user: User, immediately: bool = False) -> Dict[str, Any]:
        """Cancel user subscription"""
        try:
            if not user.subscription_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No active subscription found"
                )
            
            if immediately:
                # Cancel immediately
                subscription = stripe.Subscription.delete(user.subscription_id)
            else:
                # Cancel at period end
                subscription = stripe.Subscription.modify(
                    user.subscription_id,
                    cancel_at_period_end=True
                )
            
            # Update user subscription status
            user.subscription_status = subscription.status
            user.subscription_cancelled_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Subscription cancelled for user: {user.email}")
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription cancellation error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Subscription cancellation failed: {str(e)}"
            )
    
    async def update_subscription(self, user: User, new_price_id: str) -> Dict[str, Any]:
        """Update subscription plan"""
        try:
            if not user.subscription_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No active subscription found"
                )
            
            subscription = stripe.Subscription.retrieve(user.subscription_id)
            
            # Update subscription items
            stripe.Subscription.modify(
                user.subscription_id,
                items=[{
                    "id": subscription["items"]["data"][0]["id"],
                    "price": new_price_id
                }],
                proration_behavior="create_prorations"
            )
            
            # Update user subscription
            user.subscription_updated_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Subscription updated for user: {user.email}")
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription update error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Subscription update failed: {str(e)}"
            )
    
    async def get_subscription(self, user: User) -> Optional[Dict[str, Any]]:
        """Get user subscription details"""
        try:
            if not user.subscription_id:
                return None
            
            subscription = stripe.Subscription.retrieve(user.subscription_id)
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription retrieval error: {str(e)}")
            return None
    
    async def get_payment_methods(self, user: User) -> List[Dict[str, Any]]:
        """Get user payment methods"""
        try:
            if not user.stripe_customer_id:
                return []
            
            payment_methods = stripe.PaymentMethod.list(
                customer=user.stripe_customer_id,
                type="card"
            )
            
            return payment_methods.data
            
        except stripe.error.StripeError as e:
            logger.error(f"Payment methods retrieval error: {str(e)}")
            return []
    
    async def add_payment_method(self, user: User, payment_method_id: str) -> Dict[str, Any]:
        """Add payment method to user"""
        try:
            if not user.stripe_customer_id:
                await self.create_customer(user)
            
            # Attach payment method to customer
            payment_method = stripe.PaymentMethod.attach(
                payment_method_id,
                customer=user.stripe_customer_id
            )
            
            logger.info(f"Payment method added for user: {user.email}")
            return payment_method
            
        except stripe.error.StripeError as e:
            logger.error(f"Payment method addition error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payment method addition failed: {str(e)}"
            )
    
    async def remove_payment_method(self, user: User, payment_method_id: str) -> bool:
        """Remove payment method from user"""
        try:
            # Detach payment method
            stripe.PaymentMethod.detach(payment_method_id)
            
            logger.info(f"Payment method removed for user: {user.email}")
            return True
            
        except stripe.error.StripeError as e:
            logger.error(f"Payment method removal error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payment method removal failed: {str(e)}"
            )
    
    async def get_invoices(self, user: User, limit: int = 10) -> List[Dict[str, Any]]:
        """Get user invoices"""
        try:
            if not user.stripe_customer_id:
                return []
            
            invoices = stripe.Invoice.list(
                customer=user.stripe_customer_id,
                limit=limit
            )
            
            return invoices.data
            
        except stripe.error.StripeError as e:
            logger.error(f"Invoices retrieval error: {str(e)}")
            return []
    
    async def handle_webhook(self, payload: bytes, signature: str) -> bool:
        """Handle Stripe webhook events"""
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, settings.STRIPE_WEBHOOK_SECRET
            )
            
            if event["type"] == "customer.subscription.updated":
                await self._handle_subscription_updated(event["data"]["object"])
            elif event["type"] == "customer.subscription.deleted":
                await self._handle_subscription_deleted(event["data"]["object"])
            elif event["type"] == "invoice.payment_failed":
                await self._handle_payment_failed(event["data"]["object"])
            
            logger.info(f"Webhook processed: {event['type']}")
            return True
            
        except stripe.error.SignatureVerificationError:
            logger.error("Invalid webhook signature")
            return False
        except Exception as e:
            logger.error(f"Webhook processing error: {str(e)}")
            return False
    
    async def _handle_subscription_updated(self, subscription_data: Dict[str, Any]):
        """Handle subscription updated webhook"""
        customer_id = subscription_data["customer"]
        user = self.db.query(User).filter(User.stripe_customer_id == customer_id).first()
        
        if user:
            user.subscription_status = subscription_data["status"]
            user.subscription_updated_at = datetime.utcnow()
            self.db.commit()
    
    async def _handle_subscription_deleted(self, subscription_data: Dict[str, Any]):
        """Handle subscription deleted webhook"""
        customer_id = subscription_data["customer"]
        user = self.db.query(User).filter(User.stripe_customer_id == customer_id).first()
        
        if user:
            user.subscription_id = None
            user.subscription_status = "cancelled"
            user.subscription_cancelled_at = datetime.utcnow()
            self.db.commit()
    
    async def _handle_payment_failed(self, invoice_data: Dict[str, Any]):
        """Handle payment failed webhook"""
        customer_id = invoice_data["customer"]
        user = self.db.query(User).filter(User.stripe_customer_id == customer_id).first()
        
        if user:
            # Send payment failed notification
            from app.utils.email import email_service
            await email_service.send_notification_email(
                user.email,
                "Payment Failed",
                "Your payment could not be processed. Please update your payment method.",
                "https://yourapp.com/billing"
            )
