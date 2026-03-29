from pydantic import BaseModel
from datetime import datetime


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
