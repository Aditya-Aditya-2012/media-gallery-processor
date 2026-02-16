import boto3
from botocore.config import Config
from .config import settings

class S3Client:
    def __init__(self):
        self.s3_client = boto3.client(
            "s3",
            endpoint_url=f"http://{settings.MINIO_ENDPOINT}",
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
            config=Config(signature_version="s3v4"),
            region_name="us-east-1" # MinIO default
        )
        self.bucket_name = settings.MINIO_BUCKET_NAME

    def generate_presigned_upload_url(self, object_name: str, expiration: int = 3600):
        try:
            response = self.s3_client.generate_presigned_post(
                Bucket=self.bucket_name,
                Key=object_name,
                ExpiresIn=expiration
            )
            return response
        except Exception as e:
            print(f"Error generating presigned URL: {e}")
            return None

s3_client = S3Client()
