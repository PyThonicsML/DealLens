from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from datetime import datetime


class PhotoUploadResponse(BaseModel):
    url: str
    total_images: int


class PhotoDeleteResponse(BaseModel):
    deleted: bool
    remaining: int


class SignedUrlResponse(BaseModel):
    url: str


class LogoUploadResponse(BaseModel):
    logo_url: str


class OMExtractionResponse(BaseModel):
    extracted_data: Dict[str, Any]
    stats: Dict[str, int]
    warning: Optional[str] = None


class DealDocumentResponse(BaseModel):
    id: str
    deal_id: str
    user_id: str
    filename: str
    file_type: str
    file_size: int
    storage_path: str
    uploaded_at: datetime

    class Config:
        from_attributes = True


class DealNoteCreate(BaseModel):
    content: str


class DealNoteResponse(BaseModel):
    id: str
    deal_id: str
    user_id: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True
