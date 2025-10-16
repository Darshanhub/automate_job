"""Google Cloud Storage backend."""
from pathlib import Path
from google.cloud import storage
from google.auth.credentials import Credentials
from google.oauth2 import service_account
from app.core.config import settings
from app.core.storage.base import StorageBackend
from app.core.logging import get_logger

logger = get_logger(__name__)


class GCSBackend(StorageBackend):
    """Google Cloud Storage implementation."""
    
    def __init__(self):
        credentials: Credentials | None = None
        if settings.GCS_CREDENTIALS_PATH:
            credentials = service_account.Credentials.from_service_account_file(
                settings.GCS_CREDENTIALS_PATH
            )
        
        self.client = storage.Client(credentials=credentials)
        self.bucket = self.client.bucket(settings.GCS_BUCKET)
    
    async def upload_file(self, local_path: Path, remote_path: str) -> str:
        """Upload file to GCS."""
        blob = self.bucket.blob(remote_path)
        blob.upload_from_filename(str(local_path))
        logger.info("Uploaded file to GCS", local_path=str(local_path), remote_path=remote_path)
        return blob.public_url
    
    async def upload_bytes(self, data: bytes, remote_path: str, content_type: str) -> str:
        """Upload bytes to GCS."""
        blob = self.bucket.blob(remote_path)
        blob.upload_from_string(data, content_type=content_type)
        logger.info("Uploaded bytes to GCS", remote_path=remote_path, size=len(data))
        return blob.public_url
    
    async def download_file(self, remote_path: str, local_path: Path) -> None:
        """Download file from GCS."""
        blob = self.bucket.blob(remote_path)
        blob.download_to_filename(str(local_path))
        logger.info("Downloaded file from GCS", remote_path=remote_path, local_path=str(local_path))
    
    async def get_signed_url(self, remote_path: str, expiration: int = 3600) -> str:
        """Get signed URL for GCS object."""
        blob = self.bucket.blob(remote_path)
        url = blob.generate_signed_url(expiration=expiration)
        return url
    
    async def delete_file(self, remote_path: str) -> None:
        """Delete file from GCS."""
        blob = self.bucket.blob(remote_path)
        blob.delete()
        logger.info("Deleted file from GCS", remote_path=remote_path)
