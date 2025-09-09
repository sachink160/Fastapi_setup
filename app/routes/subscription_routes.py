"""
Subscription and payment routes
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import stripe

from app.database import get_db
from app.core.auth import get_current_verified_user
from app.core.subscription import SubscriptionService
from app.models.user import User
from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/create")
async def create_subscription(
    price_id: str,
    payment_method_id: str = None,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Create subscription for user"""
    try:
        subscription_service = SubscriptionService(db)
        subscription = await subscription_service.create_subscription(
            current_user, price_id, payment_method_id
        )
        
        logger.info(f"Subscription created for user: {current_user.email}")
        return {
            "subscription_id": subscription.id,
            "status": subscription.status,
            "client_secret": subscription.latest_invoice.payment_intent.client_secret
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Subscription creation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Subscription creation failed"
        )


@router.get("/status")
async def get_subscription_status(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get user subscription status"""
    try:
        subscription_service = SubscriptionService(db)
        subscription = await subscription_service.get_subscription(current_user)
        
        if not subscription:
            return {"status": "no_subscription"}
        
        return {
            "subscription_id": subscription.id,
            "status": subscription.status,
            "current_period_start": subscription.current_period_start,
            "current_period_end": subscription.current_period_end,
            "cancel_at_period_end": subscription.cancel_at_period_end
        }
        
    except Exception as e:
        logger.error(f"Subscription status error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Subscription status retrieval failed"
        )


@router.post("/cancel")
async def cancel_subscription(
    immediately: bool = False,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Cancel user subscription"""
    try:
        subscription_service = SubscriptionService(db)
        subscription = await subscription_service.cancel_subscription(
            current_user, immediately
        )
        
        logger.info(f"Subscription cancelled for user: {current_user.email}")
        return {
            "subscription_id": subscription.id,
            "status": subscription.status,
            "cancelled_immediately": immediately
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Subscription cancellation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Subscription cancellation failed"
        )


@router.post("/update")
async def update_subscription(
    new_price_id: str,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Update subscription plan"""
    try:
        subscription_service = SubscriptionService(db)
        subscription = await subscription_service.update_subscription(
            current_user, new_price_id
        )
        
        logger.info(f"Subscription updated for user: {current_user.email}")
        return {
            "subscription_id": subscription.id,
            "status": subscription.status
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Subscription update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Subscription update failed"
        )


@router.get("/payment-methods")
async def get_payment_methods(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get user payment methods"""
    try:
        subscription_service = SubscriptionService(db)
        payment_methods = await subscription_service.get_payment_methods(current_user)
        
        return {
            "payment_methods": [
                {
                    "id": pm.id,
                    "type": pm.type,
                    "card": {
                        "brand": pm.card.brand,
                        "last4": pm.card.last4,
                        "exp_month": pm.card.exp_month,
                        "exp_year": pm.card.exp_year
                    } if pm.card else None
                }
                for pm in payment_methods
            ]
        }
        
    except Exception as e:
        logger.error(f"Payment methods retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Payment methods retrieval failed"
        )


@router.post("/payment-methods")
async def add_payment_method(
    payment_method_id: str,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Add payment method to user"""
    try:
        subscription_service = SubscriptionService(db)
        payment_method = await subscription_service.add_payment_method(
            current_user, payment_method_id
        )
        
        logger.info(f"Payment method added for user: {current_user.email}")
        return {
            "payment_method_id": payment_method.id,
            "type": payment_method.type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Payment method addition error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Payment method addition failed"
        )


@router.delete("/payment-methods/{payment_method_id}")
async def remove_payment_method(
    payment_method_id: str,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Remove payment method from user"""
    try:
        subscription_service = SubscriptionService(db)
        await subscription_service.remove_payment_method(
            current_user, payment_method_id
        )
        
        logger.info(f"Payment method removed for user: {current_user.email}")
        return {"message": "Payment method removed successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Payment method removal error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Payment method removal failed"
        )


@router.get("/invoices")
async def get_invoices(
    limit: int = 10,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get user invoices"""
    try:
        subscription_service = SubscriptionService(db)
        invoices = await subscription_service.get_invoices(current_user, limit)
        
        return {
            "invoices": [
                {
                    "id": invoice.id,
                    "amount_paid": invoice.amount_paid,
                    "amount_due": invoice.amount_due,
                    "currency": invoice.currency,
                    "status": invoice.status,
                    "created": invoice.created,
                    "period_start": invoice.period_start,
                    "period_end": invoice.period_end,
                    "invoice_pdf": invoice.invoice_pdf
                }
                for invoice in invoices
            ]
        }
        
    except Exception as e:
        logger.error(f"Invoices retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Invoices retrieval failed"
        )


@router.post("/webhook")
async def handle_webhook(
    request: Request,
    db: Session = Depends(get_db)
):
    """Handle Stripe webhook events"""
    try:
        payload = await request.body()
        signature = request.headers.get("stripe-signature")
        
        if not signature:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing stripe-signature header"
            )
        
        subscription_service = SubscriptionService(db)
        success = await subscription_service.handle_webhook(payload, signature)
        
        if success:
            return {"status": "success"}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Webhook processing failed"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook processing failed"
        )


@router.get("/prices")
async def get_available_prices():
    """Get available subscription prices"""
    try:
        if not settings.STRIPE_SECRET_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Payment service not configured"
            )
        
        prices = stripe.Price.list(active=True, expand=['data.product'])
        
        return {
            "prices": [
                {
                    "id": price.id,
                    "unit_amount": price.unit_amount,
                    "currency": price.currency,
                    "recurring": price.recurring,
                    "product": {
                        "id": price.product.id,
                        "name": price.product.name,
                        "description": price.product.description
                    }
                }
                for price in prices.data
            ]
        }
        
    except stripe.error.StripeError as e:
        logger.error(f"Stripe prices retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Price retrieval failed: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Prices retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Prices retrieval failed"
        )
