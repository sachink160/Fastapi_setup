"""
User Pydantic schemas
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, validator
from uuid import UUID


class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    phone_number: Optional[str] = Field(None, max_length=20)
    bio: Optional[str] = Field(None, max_length=1000)
    timezone: str = Field("UTC", max_length=50)
    language: str = Field("en", max_length=10)
    email_notifications: bool = True
    sms_notifications: bool = False
    push_notifications: bool = True


class UserCreate(UserBase):
    """User creation schema"""
    password: str = Field(..., min_length=8, max_length=100)
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v


class UserUpdate(BaseModel):
    """User update schema"""
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    phone_number: Optional[str] = Field(None, max_length=20)
    bio: Optional[str] = Field(None, max_length=1000)
    timezone: Optional[str] = Field(None, max_length=50)
    language: Optional[str] = Field(None, max_length=10)
    email_notifications: Optional[bool] = None
    sms_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None
    avatar_url: Optional[str] = Field(None, max_length=500)


class UserLogin(BaseModel):
    """User login schema"""
    email: EmailStr
    password: str = Field(..., min_length=1)


class PasswordChange(BaseModel):
    """Password change schema"""
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=100)
    
    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('New password must be at least 8 characters long')
        return v


class PasswordReset(BaseModel):
    """Password reset schema"""
    token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=100)
    
    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('New password must be at least 8 characters long')
        return v


class TokenResponse(BaseModel):
    """Token response schema"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(UserBase):
    """User response schema"""
    id: UUID
    is_active: bool
    is_verified: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime]
    verified_at: Optional[datetime]
    avatar_url: Optional[str]
    subscription_id: Optional[str]
    subscription_status: Optional[str]
    subscription_created_at: Optional[datetime]
    subscription_updated_at: Optional[datetime]
    subscription_cancelled_at: Optional[datetime]
    stripe_customer_id: Optional[str]
    api_key_created_at: Optional[datetime]
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class UserProfile(UserResponse):
    """User profile schema with additional computed fields"""
    is_subscribed: bool
    subscription_expired: bool


class UserList(BaseModel):
    """User list schema"""
    id: UUID
    email: str
    full_name: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login: Optional[datetime]
    subscription_status: Optional[str]
    
    class Config:
        from_attributes = True


class EmailVerification(BaseModel):
    """Email verification schema"""
    token: str = Field(..., min_length=1)


class PasswordResetRequest(BaseModel):
    """Password reset request schema"""
    email: EmailStr


class APIKeyResponse(BaseModel):
    """API key response schema"""
    api_key: str
    created_at: datetime


class UserStats(BaseModel):
    """User statistics schema"""
    total_users: int
    active_users: int
    verified_users: int
    subscribed_users: int
    new_users_today: int
    new_users_this_week: int
    new_users_this_month: int


class UserSearch(BaseModel):
    """User search schema"""
    query: Optional[str] = Field(None, min_length=1, max_length=100)
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    subscription_status: Optional[str] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
