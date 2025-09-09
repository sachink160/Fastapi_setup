"""
User management routes
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.database import get_db
from app.core.auth import get_current_user, get_current_active_user, get_current_verified_user
from app.core.auth import AuthService
from app.models.user import User
from app.schemas.user_schema import (
    UserResponse,
    UserUpdate,
    UserList,
    UserProfile,
    APIKeyResponse,
    UserStats,
    UserSearch
)
from app.utils.pagination import PaginationParams, PaginatedResponse
from app.utils.common import generate_api_key, hash_api_key
from app.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/me", response_model=UserProfile)
async def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    """Get current user profile"""
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_my_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update current user profile"""
    try:
        # Update only provided fields
        update_data = user_update.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(current_user, field):
                setattr(current_user, field, value)
        
        db.commit()
        db.refresh(current_user)
        
        logger.info(f"Profile updated for user: {current_user.email}")
        return current_user
        
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Profile update failed"
        )


@router.delete("/me")
async def deactivate_my_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deactivate current user account"""
    try:
        current_user.is_active = False
        db.commit()
        
        logger.info(f"Account deactivated for user: {current_user.email}")
        return {"message": "Account deactivated successfully"}
        
    except Exception as e:
        logger.error(f"Account deactivation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Account deactivation failed"
        )


@router.post("/me/api-key", response_model=APIKeyResponse)
async def generate_my_api_key(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Generate API key for current user"""
    try:
        # Generate new API key
        api_key = generate_api_key()
        hashed_key = hash_api_key(api_key)
        
        # Update user
        current_user.api_key = hashed_key
        current_user.api_key_created_at = db.func.now()
        db.commit()
        
        logger.info(f"API key generated for user: {current_user.email}")
        return APIKeyResponse(
            api_key=api_key,
            created_at=current_user.api_key_created_at
        )
        
    except Exception as e:
        logger.error(f"API key generation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API key generation failed"
        )


@router.delete("/me/api-key")
async def revoke_my_api_key(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Revoke API key for current user"""
    try:
        current_user.api_key = None
        current_user.api_key_created_at = None
        db.commit()
        
        logger.info(f"API key revoked for user: {current_user.email}")
        return {"message": "API key revoked successfully"}
        
    except Exception as e:
        logger.error(f"API key revocation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API key revocation failed"
        )


@router.get("/", response_model=PaginatedResponse[UserList])
async def list_users(
    pagination: PaginationParams = Depends(),
    search: Optional[str] = Query(None, description="Search query"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    is_verified: Optional[bool] = Query(None, description="Filter by verified status"),
    subscription_status: Optional[str] = Query(None, description="Filter by subscription status"),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """List users with pagination and filters (admin only)"""
    try:
        # Check if user is superuser
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        # Build query
        query = db.query(User)
        
        # Apply filters
        if search:
            query = query.filter(
                User.email.contains(search) |
                User.full_name.contains(search)
            )
        
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        if is_verified is not None:
            query = query.filter(User.is_verified == is_verified)
        
        if subscription_status:
            query = query.filter(User.subscription_status == subscription_status)
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        users = query.offset(pagination.offset).limit(pagination.size).all()
        
        # Convert to response format
        user_list = [UserList.from_orm(user) for user in users]
        
        return PaginatedResponse.create(
            items=user_list,
            total=total,
            page=pagination.page,
            size=pagination.size
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User listing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="User listing failed"
        )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get user by ID (admin only)"""
    try:
        # Check if user is superuser
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="User retrieval failed"
        )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_update: UserUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Update user by ID (admin only)"""
    try:
        # Check if user is superuser
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update only provided fields
        update_data = user_update.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        
        db.commit()
        db.refresh(user)
        
        logger.info(f"User updated: {user.email}")
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="User update failed"
        )


@router.delete("/{user_id}")
async def delete_user(
    user_id: UUID,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Delete user by ID (admin only)"""
    try:
        # Check if user is superuser
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Soft delete - deactivate user
        user.is_active = False
        db.commit()
        
        logger.info(f"User deactivated: {user.email}")
        return {"message": "User deactivated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="User deletion failed"
        )


@router.get("/stats/overview", response_model=UserStats)
async def get_user_stats(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get user statistics (admin only)"""
    try:
        # Check if user is superuser
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        from sqlalchemy import func, and_
        from datetime import datetime, timedelta
        
        now = datetime.utcnow()
        today = now.date()
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        
        # Get basic counts
        total_users = db.query(User).count()
        active_users = db.query(User).filter(User.is_active == True).count()
        verified_users = db.query(User).filter(User.is_verified == True).count()
        subscribed_users = db.query(User).filter(
            User.subscription_status.in_(["active", "trialing"])
        ).count()
        
        # Get new user counts
        new_users_today = db.query(User).filter(
            func.date(User.created_at) == today
        ).count()
        
        new_users_this_week = db.query(User).filter(
            User.created_at >= week_ago
        ).count()
        
        new_users_this_month = db.query(User).filter(
            User.created_at >= month_ago
        ).count()
        
        return UserStats(
            total_users=total_users,
            active_users=active_users,
            verified_users=verified_users,
            subscribed_users=subscribed_users,
            new_users_today=new_users_today,
            new_users_this_week=new_users_this_week,
            new_users_this_month=new_users_this_month
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="User statistics retrieval failed"
        )
