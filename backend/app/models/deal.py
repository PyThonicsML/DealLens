from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime
from .proforma import ProformaModel

class DealBase(BaseModel):
    name: str = Field(..., description="Name of the deal or project")
    description: Optional[str] = Field(None, description="Optional description of the deal")
    proforma_data: ProformaModel = Field(..., description="The complete proforma input data structure")

class DealCreate(DealBase):
    pass

class DealResponse(DealBase):
    id: str = Field(..., description="Unique UUID for the deal")
    user_id: str = Field(..., description="ID of the user who owns this deal")
    status: str = Field("active", description="Deal status: active, draft, deleted")
    created_at: datetime = Field(..., description="Timestamp of when the deal was created")
    updated_at: datetime = Field(..., description="Timestamp of when the deal was last updated")
    
    model_config = ConfigDict(from_attributes=True)
