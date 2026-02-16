from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UploadUrlRequest(BaseModel):
    filename: str
    content_type: str

class UploadUrlResponse(BaseModel):
    upload_url: str
    fields: dict
    file_id: str

class MediaCreate(BaseModel):
    filename: str
    file_id: str
    original_url: str

class MediaResponse(MediaCreate):
    id: int
    status: str
    thumbnail_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
