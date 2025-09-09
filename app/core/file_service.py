"""
File management service
"""

import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any, BinaryIO
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile
from fastapi.responses import FileResponse
import aiofiles
from PIL import Image

from app.database import get_db
from app.models.user import User
from app.config import settings
from app.utils.common import (
    sanitize_filename,
    get_file_extension,
    is_safe_file_type,
    calculate_file_hash,
    format_file_size
)
from app.logger import get_logger

logger = get_logger(__name__)


class FileService:
    """File management service"""
    
    def __init__(self, db: Session):
        self.db = db
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    async def upload_file(
        self,
        file: UploadFile,
        user: User,
        folder: str = "general"
    ) -> Dict[str, Any]:
        """Upload file for user"""
        try:
            # Validate file type
            if not is_safe_file_type(file.filename, settings.ALLOWED_FILE_TYPES):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File type not allowed. Allowed types: {settings.ALLOWED_FILE_TYPES}"
                )
            
            # Check file size
            if file.size and file.size > settings.MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File too large. Maximum size: {format_file_size(settings.MAX_FILE_SIZE)}"
                )
            
            # Sanitize filename
            safe_filename = sanitize_filename(file.filename)
            file_extension = get_file_extension(safe_filename)
            
            # Create user folder
            user_folder = self.upload_dir / str(user.id) / folder
            user_folder.mkdir(parents=True, exist_ok=True)
            
            # Generate unique filename
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            unique_filename = f"{timestamp}_{safe_filename}"
            file_path = user_folder / unique_filename
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            # Calculate file hash
            file_hash = calculate_file_hash(file_path)
            
            # Get file info
            file_info = {
                "filename": safe_filename,
                "unique_filename": unique_filename,
                "file_path": str(file_path),
                "file_size": file.size or len(content),
                "file_type": file.content_type,
                "file_extension": file_extension,
                "file_hash": file_hash,
                "uploaded_at": datetime.utcnow(),
                "user_id": str(user.id),
                "folder": folder
            }
            
            logger.info(f"File uploaded: {unique_filename} by user {user.email}")
            return file_info
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"File upload error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="File upload failed"
            )
    
    async def get_file(self, file_path: str, user: User) -> FileResponse:
        """Get file for download"""
        try:
            path = Path(file_path)
            
            # Security check - ensure file is in user's directory
            if not str(path).startswith(str(self.upload_dir / str(user.id))):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied"
                )
            
            if not path.exists():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="File not found"
                )
            
            return FileResponse(
                path=path,
                filename=path.name,
                media_type='application/octet-stream'
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"File retrieval error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="File retrieval failed"
            )
    
    async def delete_file(self, file_path: str, user: User) -> bool:
        """Delete file"""
        try:
            path = Path(file_path)
            
            # Security check - ensure file is in user's directory
            if not str(path).startswith(str(self.upload_dir / str(user.id))):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied"
                )
            
            if path.exists():
                path.unlink()
                logger.info(f"File deleted: {file_path} by user {user.email}")
                return True
            
            return False
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"File deletion error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="File deletion failed"
            )
    
    async def list_user_files(
        self,
        user: User,
        folder: Optional[str] = None,
        file_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List user files"""
        try:
            user_folder = self.upload_dir / str(user.id)
            if not user_folder.exists():
                return []
            
            files = []
            search_folder = user_folder / folder if folder else user_folder
            
            if search_folder.exists():
                for file_path in search_folder.rglob("*"):
                    if file_path.is_file():
                        # Apply file type filter
                        if file_type and get_file_extension(file_path.name) != f".{file_type}":
                            continue
                        
                        file_info = {
                            "filename": file_path.name,
                            "file_path": str(file_path),
                            "file_size": file_path.stat().st_size,
                            "file_extension": get_file_extension(file_path.name),
                            "created_at": datetime.fromtimestamp(file_path.stat().st_ctime),
                            "modified_at": datetime.fromtimestamp(file_path.stat().st_mtime),
                            "relative_path": str(file_path.relative_to(user_folder))
                        }
                        files.append(file_info)
            
            # Sort by modification time (newest first)
            files.sort(key=lambda x: x["modified_at"], reverse=True)
            
            return files
            
        except Exception as e:
            logger.error(f"File listing error: {str(e)}")
            return []
    
    async def create_thumbnail(
        self,
        image_path: str,
        user: User,
        size: tuple = (200, 200)
    ) -> Optional[str]:
        """Create thumbnail for image"""
        try:
            path = Path(image_path)
            
            # Security check
            if not str(path).startswith(str(self.upload_dir / str(user.id))):
                return None
            
            if not path.exists():
                return None
            
            # Check if it's an image
            try:
                with Image.open(path) as img:
                    # Create thumbnail
                    img.thumbnail(size, Image.Resampling.LANCZOS)
                    
                    # Save thumbnail
                    thumbnail_path = path.parent / f"thumb_{path.name}"
                    img.save(thumbnail_path, "JPEG", quality=85)
                    
                    logger.info(f"Thumbnail created: {thumbnail_path}")
                    return str(thumbnail_path)
                    
            except Exception:
                # Not an image or can't process
                return None
                
        except Exception as e:
            logger.error(f"Thumbnail creation error: {str(e)}")
            return None
    
    async def get_storage_usage(self, user: User) -> Dict[str, Any]:
        """Get user storage usage"""
        try:
            user_folder = self.upload_dir / str(user.id)
            if not user_folder.exists():
                return {"total_size": 0, "file_count": 0}
            
            total_size = 0
            file_count = 0
            
            for file_path in user_folder.rglob("*"):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
                    file_count += 1
            
            return {
                "total_size": total_size,
                "file_count": file_count,
                "formatted_size": format_file_size(total_size)
            }
            
        except Exception as e:
            logger.error(f"Storage usage calculation error: {str(e)}")
            return {"total_size": 0, "file_count": 0}
    
    async def cleanup_old_files(self, days: int = 30) -> int:
        """Clean up files older than specified days"""
        try:
            cutoff_date = datetime.utcnow().timestamp() - (days * 24 * 3600)
            deleted_count = 0
            
            for file_path in self.upload_dir.rglob("*"):
                if file_path.is_file() and file_path.stat().st_mtime < cutoff_date:
                    file_path.unlink()
                    deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} old files")
            return deleted_count
            
        except Exception as e:
            logger.error(f"File cleanup error: {str(e)}")
            return 0
