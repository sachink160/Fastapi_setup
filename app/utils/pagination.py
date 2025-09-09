"""
Pagination utilities
"""

from typing import List, Optional, TypeVar, Generic
from pydantic import BaseModel, Field
from math import ceil

T = TypeVar('T')


class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(1, ge=1, description="Page number (1-based)")
    size: int = Field(20, ge=1, le=100, description="Page size (1-100)")
    
    @property
    def offset(self) -> int:
        """Calculate offset for database queries"""
        return (self.page - 1) * self.size


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response model"""
    items: List[T] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Page size")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")
    
    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        page: int,
        size: int
    ) -> "PaginatedResponse[T]":
        """Create paginated response"""
        pages = ceil(total / size) if total > 0 else 1
        
        return cls(
            items=items,
            total=total,
            page=page,
            size=size,
            pages=pages,
            has_next=page < pages,
            has_prev=page > 1
        )


def paginate_query(query, pagination: PaginationParams):
    """Apply pagination to SQLAlchemy query"""
    return query.offset(pagination.offset).limit(pagination.size)


def create_paginated_response(
    items: List[T],
    total: int,
    pagination: PaginationParams
) -> PaginatedResponse[T]:
    """Create paginated response from items and pagination params"""
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=pagination.page,
        size=pagination.size
    )


class CursorPaginationParams(BaseModel):
    """Cursor-based pagination parameters"""
    cursor: Optional[str] = Field(None, description="Cursor for pagination")
    limit: int = Field(20, ge=1, le=100, description="Number of items to return")


class CursorPaginatedResponse(BaseModel, Generic[T]):
    """Cursor-based paginated response model"""
    items: List[T] = Field(..., description="List of items")
    next_cursor: Optional[str] = Field(None, description="Cursor for next page")
    has_next: bool = Field(..., description="Whether there is a next page")


def create_cursor_paginated_response(
    items: List[T],
    next_cursor: Optional[str] = None,
    limit: int = 20
) -> CursorPaginatedResponse[T]:
    """Create cursor-based paginated response"""
    has_next = len(items) > limit
    if has_next:
        items = items[:limit]
    
    return CursorPaginatedResponse(
        items=items,
        next_cursor=next_cursor,
        has_next=has_next
    )
