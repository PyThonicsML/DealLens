from pydantic import BaseModel, ConfigDict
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
    model_config = ConfigDict(from_attributes=True)

    id: str
    deal_id: str
    user_id: str
    filename: str
    file_type: str
    file_size: int
    storage_path: str
    uploaded_at: datetime


class DealNoteCreate(BaseModel):
    content: str


class DealNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    deal_id: str
    user_id: str
    content: str
    created_at: datetime
