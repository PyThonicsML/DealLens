from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CompanyProfileUpdate(BaseModel):
    company_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    tagline: Optional[str] = None


class CompanyProfileResponse(BaseModel):
    id: str
    user_id: str
    company_name: Optional[str] = None
    logo_url: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    tagline: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
