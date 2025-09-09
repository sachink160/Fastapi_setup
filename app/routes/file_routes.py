"""
File upload and management routes
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pathlib import Path

from app.database import get_db
from app.core.auth import get_current_verified_user
from app.core.file_service import FileService
from app.models.user import User
from app.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    folder: str = Query("general", description="Folder to store file in"),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Upload a file"""
    try:
        file_service = FileService(db)
        file_info = await file_service.upload_file(file, current_user, folder)
        
        logger.info(f"File uploaded: {file_info['unique_filename']} by user {current_user.email}")
        return {
            "message": "File uploaded successfully",
            "file_info": file_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File upload failed"
        )


@router.get("/download/{file_path:path}")
async def download_file(
    file_path: str,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Download a file"""
    try:
        file_service = FileService(db)
        return await file_service.get_file(file_path, current_user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File download error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File download failed"
        )


@router.delete("/{file_path:path}")
async def delete_file(
    file_path: str,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Delete a file"""
    try:
        file_service = FileService(db)
        success = await file_service.delete_file(file_path, current_user)
        
        if success:
            logger.info(f"File deleted: {file_path} by user {current_user.email}")
            return {"message": "File deleted successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File deletion failed"
        )


@router.get("/list")
async def list_files(
    folder: Optional[str] = Query(None, description="Filter by folder"),
    file_type: Optional[str] = Query(None, description="Filter by file type (extension)"),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """List user files"""
    try:
        file_service = FileService(db)
        files = await file_service.list_user_files(current_user, folder, file_type)
        
        return {
            "files": files,
            "total": len(files)
        }
        
    except Exception as e:
        logger.error(f"File listing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File listing failed"
        )


@router.post("/thumbnail/{file_path:path}")
async def create_thumbnail(
    file_path: str,
    size: int = Query(200, description="Thumbnail size"),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Create thumbnail for image file"""
    try:
        file_service = FileService(db)
        thumbnail_path = await file_service.create_thumbnail(
            file_path, current_user, (size, size)
        )
        
        if thumbnail_path:
            logger.info(f"Thumbnail created: {thumbnail_path} by user {current_user.email}")
            return {
                "message": "Thumbnail created successfully",
                "thumbnail_path": thumbnail_path
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not create thumbnail. File may not be an image."
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Thumbnail creation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Thumbnail creation failed"
        )


@router.get("/storage/usage")
async def get_storage_usage(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get user storage usage"""
    try:
        file_service = FileService(db)
        usage = await file_service.get_storage_usage(current_user)
        
        return {
            "storage_usage": usage
        }
        
    except Exception as e:
        logger.error(f"Storage usage calculation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Storage usage calculation failed"
        )


@router.post("/cleanup")
async def cleanup_old_files(
    days: int = Query(30, description="Delete files older than this many days"),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Clean up old files (admin only)"""
    try:
        # Check if user is superuser
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        file_service = FileService(db)
        deleted_count = await file_service.cleanup_old_files(days)
        
        logger.info(f"File cleanup completed: {deleted_count} files deleted")
        return {
            "message": f"Cleanup completed successfully",
            "deleted_files": deleted_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File cleanup error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File cleanup failed"
        )
