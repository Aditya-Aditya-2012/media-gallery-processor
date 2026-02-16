from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..models import Media
from ..schemas import UploadUrlRequest, UploadUrlResponse, MediaCreate, MediaResponse
from ..s3 import s3_client
import uuid

router = APIRouter(
    prefix="/media",
    tags=["media"]
)

@router.post("/upload-url", response_model=UploadUrlResponse)
async def get_upload_url(request: UploadUrlRequest):
    # Generate a unique filename to prevent collisions
    file_extension = request.filename.split('.')[-1] if '.' in request.filename else 'bin'
    unique_filename = f"{uuid.uuid4()}.{file_extension}"
    
    presigned_data = s3_client.generate_presigned_upload_url(unique_filename)
    
    if not presigned_data:
        raise HTTPException(status_code=500, detail="Could not generate upload URL")
        
    return {
        "upload_url": presigned_data['url'],
        "fields": presigned_data['fields'],
        "file_id": unique_filename
    }

@router.post("/", response_model=MediaResponse)
async def create_media(media: MediaCreate, db: AsyncSession = Depends(get_db)):
    db_media = Media(
        filename=media.filename,
        file_id=media.file_id,
        original_url=media.original_url,
        status="pending"
    )
    db.add(db_media)
    await db.commit()
    await db.refresh(db_media)
    
    # Trigger Background Task
    from ..worker import process_image
    process_image.delay(db_media.file_id)
    
    return db_media

from typing import List
from sqlalchemy import select

@router.get("/", response_model=List[MediaResponse])
async def list_media(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Media).order_by(Media.created_at.desc()).offset(skip).limit(limit))
    return result.scalars().all()

@router.get("/{file_id}", response_model=MediaResponse)
async def get_media(file_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Media).where(Media.file_id == file_id))
    media = result.scalars().first()
    if not media:
        raise HTTPException(status_code=404, detail="Media not found")
    return media
