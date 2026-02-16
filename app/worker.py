from celery import Celery
from .config import settings
import time
import boto3
from botocore.config import Config
from PIL import Image
import io
from .database import SyncSessionLocal
from .models import Media

# Initialize Celery
celery_app = Celery(
    "worker",
    broker=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/0",
    backend=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/0"
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

@celery_app.task
def test_task(param):
    time.sleep(10)
    return f"Task complete: {param}"

@celery_app.task(bind=True, max_retries=3)
def process_image(self, file_id: str):
    # Initialize S3 Client inside the task (Process-Safe)
    s3_client = boto3.client(
        "s3",
        endpoint_url=f"http://{settings.MINIO_ENDPOINT}",
        aws_access_key_id=settings.MINIO_ACCESS_KEY,
        aws_secret_access_key=settings.MINIO_SECRET_KEY,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1"
    )

    db = SyncSessionLocal()
    try:
        # 1. Get DB Record
        media = db.query(Media).filter(Media.file_id == file_id).first()
        if not media:
            return f"Media not found: {file_id}"
        
        media.status = "processing"
        db.commit()
        
        print(f"Processing image: {file_id}")

        # 2. Download from MinIO
        file_stream = io.BytesIO()
        try:
            s3_client.download_fileobj(settings.MINIO_BUCKET_NAME, file_id, file_stream)
        except Exception as e:
            media.status = "failed"
            db.commit()
            raise e
            
        file_stream.seek(0)
        
        # 3. Resize Image
        try:
            with Image.open(file_stream) as img:
                img.thumbnail((200, 200))
                
                thumb_stream = io.BytesIO()
                img.save(thumb_stream, format=img.format)
                thumb_stream.seek(0)
                
                # 4. Upload Thumbnail
                thumb_filename = f"thumb_{file_id}"
                s3_client.upload_fileobj(
                    thumb_stream,
                    settings.MINIO_BUCKET_NAME,
                    thumb_filename,
                    ExtraArgs={'ContentType': f"image/{img.format.lower()}"}
                )
                
                # 5. Update DB
                media.thumbnail_url = f"http://{settings.MINIO_ENDPOINT}/{settings.MINIO_BUCKET_NAME}/{thumb_filename}"
                media.status = "completed"
                db.commit()
                
                return f"Successfully processed {file_id}"
                
        except Exception as e:
            print(f"Error processing image: {e}")
            media.status = "failed"
            db.commit()
            raise self.retry(exc=e, countdown=10)

    except Exception as e:
        print(f"Critical Worker Error: {e}")
        # Ensure we close DB session
        raise e
    finally:
        db.close()
