"""Storage abstraction layer."""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional


class StorageBackend(ABC):
    """Abstract storage backend interface."""
    
    @abstractmethod
    async def upload_file(self, local_path: Path, remote_path: str) -> str:
        """Upload file and return public URL."""
        pass
    
    @abstractmethod
    async def upload_bytes(self, data: bytes, remote_path: str, content_type: str) -> str:
        """Upload bytes and return public URL."""
        pass
    
    @abstractmethod
    async def download_file(self, remote_path: str, local_path: Path) -> None:
        """Download file from storage."""
        pass
    
    @abstractmethod
    async def get_signed_url(self, remote_path: str, expiration: int = 3600) -> str:
        """Get signed URL for temporary access."""
        pass
    
    @abstractmethod
    async def delete_file(self, remote_path: str) -> None:
        """Delete file from storage."""
        pass


def get_storage_backend() -> StorageBackend:
    """Get configured storage backend."""
    from app.core.config import settings
    
    if settings.STORAGE_BACKEND == "gcs":
        from app.core.storage.gcs import GCSBackend
        return GCSBackend()
    elif settings.STORAGE_BACKEND == "s3":
        from app.core.storage.s3 import S3Backend
        return S3Backend()
    elif settings.STORAGE_BACKEND == "local":
        from app.core.storage.local import LocalBackend
        return LocalBackend()
    else:
        raise ValueError(f"Unknown storage backend: {settings.STORAGE_BACKEND}")
