"""Local filesystem storage backend."""
import os
import shutil
from pathlib import Path
from typing import Optional
from app.core.storage.base import StorageBackend
from app.core.logging import get_logger

logger = get_logger(__name__)


class LocalBackend(StorageBackend):
    """Local filesystem storage backend for artifacts."""
    
    def __init__(self):
        """Initialize local storage backend."""
        # Store artifacts in the local artifacts directory
        self.base_path = Path("/app/artifacts")
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info("Initialized local storage backend", path=str(self.base_path))
    
    async def upload_file(self, local_path: Path, remote_path: str) -> str:
        """
        Copy file to local artifacts directory.
        
        Args:
            local_path: Path to local file
            remote_path: Relative path within artifacts directory
            
        Returns:
            Local file path
        """
        try:
            # Create destination path
            dest_path = self.base_path / remote_path
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Check if source and destination are the same
            if Path(local_path).resolve() == dest_path.resolve():
                logger.info("File already in correct location", path=str(dest_path))
                return str(dest_path)
            
            # Copy file
            shutil.copy2(str(local_path), dest_path)
            
            logger.info("Copied file to local storage", src=str(local_path), dest=str(dest_path))
            return str(dest_path)
            
        except Exception as e:
            logger.error("Failed to copy file", error=str(e), path=str(local_path))
            raise
    
    async def upload_bytes(self, data: bytes, remote_path: str, content_type: str) -> str:
        """
        Write bytes to local artifacts directory.
        
        Args:
            data: Bytes to write
            remote_path: Relative path within artifacts directory
            content_type: MIME type (ignored for local storage)
            
        Returns:
            Local file path
        """
        try:
            dest_path = self.base_path / remote_path
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write bytes
            dest_path.write_bytes(data)
            
            logger.info("Wrote bytes to local storage", dest=str(dest_path), size=len(data))
            return str(dest_path)
            
        except Exception as e:
            logger.error("Failed to write bytes", error=str(e), path=remote_path)
            raise
    
    async def download_file(self, remote_path: str, local_path: Path) -> None:
        """
        Copy file from artifacts directory to specified location.
        
        Args:
            remote_path: Relative path within artifacts directory
            local_path: Destination path
        """
        try:
            src_path = self.base_path / remote_path
            
            if not src_path.exists():
                raise FileNotFoundError(f"File not found: {src_path}")
            
            # Create destination directory
            local_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy file
            shutil.copy2(src_path, local_path)
            
            logger.info("Downloaded file from local storage", src=str(src_path), dest=str(local_path))
            
        except Exception as e:
            logger.error("Failed to download file", error=str(e), path=remote_path)
            raise
    
    async def get_signed_url(self, remote_path: str, expiration: int = 3600) -> str:
        """
        Get file path (local storage doesn't use signed URLs).
        
        Args:
            remote_path: Relative path within artifacts directory
            expiration: Ignored for local storage
            
        Returns:
            Local file path
        """
        file_path = self.base_path / remote_path
        return str(file_path)
    
    async def delete_file(self, remote_path: str) -> None:
        """
        Delete file from artifacts directory.
        
        Args:
            remote_path: Relative path within artifacts directory
        """
        try:
            file_path = self.base_path / remote_path
            
            if file_path.exists():
                file_path.unlink()
                logger.info("Deleted file from local storage", path=str(file_path))
            else:
                logger.warning("File not found for deletion", path=str(file_path))
                
        except Exception as e:
            logger.error("Failed to delete file", error=str(e), path=remote_path)
            raise
    
    async def list_files(self, prefix: str = "") -> list[str]:
        """
        List files in artifacts directory.
        
        Args:
            prefix: Directory prefix to filter by
            
        Returns:
            List of file paths relative to base path
        """
        try:
            search_path = self.base_path / prefix if prefix else self.base_path
            
            if not search_path.exists():
                return []
            
            files = []
            for path in search_path.rglob("*"):
                if path.is_file():
                    # Get path relative to base_path
                    rel_path = path.relative_to(self.base_path)
                    files.append(str(rel_path))
            
            logger.info("Listed files", count=len(files), prefix=prefix)
            return files
            
        except Exception as e:
            logger.error("Failed to list files", error=str(e), prefix=prefix)
            return []
