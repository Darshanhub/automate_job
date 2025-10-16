"""AWS S3 storage backend."""
from pathlib import Path
import boto3
from botocore.exceptions import ClientError
from app.core.config import settings
from app.core.storage.base import StorageBackend
from app.core.logging import get_logger

logger = get_logger(__name__)


class S3Backend(StorageBackend):
    """AWS S3 implementation."""
    
    def __init__(self):
        self.client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self.bucket = settings.AWS_BUCKET
    
    async def upload_file(self, local_path: Path, remote_path: str) -> str:
        """Upload file to S3."""
        try:
            self.client.upload_file(str(local_path), self.bucket, remote_path)
            logger.info("Uploaded file to S3", local_path=str(local_path), remote_path=remote_path)
            return f"https://{self.bucket}.s3.{settings.AWS_REGION}.amazonaws.com/{remote_path}"
        except ClientError as e:
            logger.error("Failed to upload file to S3", error=str(e))
            raise
    
    async def upload_bytes(self, data: bytes, remote_path: str, content_type: str) -> str:
        """Upload bytes to S3."""
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=remote_path,
                Body=data,
                ContentType=content_type,
            )
            logger.info("Uploaded bytes to S3", remote_path=remote_path, size=len(data))
            return f"https://{self.bucket}.s3.{settings.AWS_REGION}.amazonaws.com/{remote_path}"
        except ClientError as e:
            logger.error("Failed to upload bytes to S3", error=str(e))
            raise
    
    async def download_file(self, remote_path: str, local_path: Path) -> None:
        """Download file from S3."""
        try:
            self.client.download_file(self.bucket, remote_path, str(local_path))
            logger.info("Downloaded file from S3", remote_path=remote_path, local_path=str(local_path))
        except ClientError as e:
            logger.error("Failed to download file from S3", error=str(e))
            raise
    
    async def get_signed_url(self, remote_path: str, expiration: int = 3600) -> str:
        """Get signed URL for S3 object."""
        try:
            url = self.client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket, 'Key': remote_path},
                ExpiresIn=expiration,
            )
            return url
        except ClientError as e:
            logger.error("Failed to generate signed URL", error=str(e))
            raise
    
    async def delete_file(self, remote_path: str) -> None:
        """Delete file from S3."""
        try:
            self.client.delete_object(Bucket=self.bucket, Key=remote_path)
            logger.info("Deleted file from S3", remote_path=remote_path)
        except ClientError as e:
            logger.error("Failed to delete file from S3", error=str(e))
            raise
