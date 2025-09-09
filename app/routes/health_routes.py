"""
Health check and status routes
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
from typing import Dict, Any

from app.database import get_db
from app.utils.cache import cache_service
from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": settings.PROJECT_NAME,
        "version": "1.0.0"
    }


@router.get("/health/detailed")
async def detailed_health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Detailed health check with database and cache status"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
        "checks": {
            "database": {"status": "unknown", "response_time_ms": None},
            "cache": {"status": "unknown", "response_time_ms": None}
        }
    }
    
    # Check database
    try:
        start_time = datetime.utcnow()
        db.execute(text("SELECT 1"))
        end_time = datetime.utcnow()
        
        health_status["checks"]["database"] = {
            "status": "healthy",
            "response_time_ms": (end_time - start_time).total_seconds() * 1000
        }
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "unhealthy"
    
    # Check cache
    try:
        start_time = datetime.utcnow()
        await cache_service.set("health_check", "ok", expire=10)
        await cache_service.get("health_check")
        end_time = datetime.utcnow()
        
        health_status["checks"]["cache"] = {
            "status": "healthy",
            "response_time_ms": (end_time - start_time).total_seconds() * 1000
        }
    except Exception as e:
        logger.error(f"Cache health check failed: {str(e)}")
        health_status["checks"]["cache"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        # Cache failure doesn't make the whole service unhealthy
    
    return health_status


@router.get("/status")
async def service_status() -> Dict[str, Any]:
    """Service status information"""
    return {
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
        "environment": "development" if settings.DEBUG else "production",
        "debug": settings.DEBUG,
        "features": {
            "email": bool(settings.SMTP_HOST),
            "cache": bool(settings.REDIS_URL),
            "payments": bool(settings.STRIPE_SECRET_KEY),
            "notifications": bool(settings.TWILIO_ACCOUNT_SID),
            "ai": bool(settings.OPENAI_API_KEY or settings.ANTHROPIC_API_KEY)
        },
        "uptime": "N/A",  # Would need to track start time
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/metrics")
async def service_metrics(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Service metrics endpoint"""
    try:
        # Get basic database metrics
        user_count = db.execute(text("SELECT COUNT(*) FROM users")).scalar()
        active_users = db.execute(text("SELECT COUNT(*) FROM users WHERE is_active = true")).scalar()
        
        return {
            "users": {
                "total": user_count,
                "active": active_users,
                "inactive": user_count - active_users
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Metrics collection failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to collect metrics"
        )
