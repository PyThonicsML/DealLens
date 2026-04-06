"""Scenario models — methodology comparison per deal."""

from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field

from app.models.proforma import ModelSettings


class ScenarioPreset(str, Enum):
    conservative_lender = "conservative_lender"
    aggressive_sponsor = "aggressive_sponsor"
    institutional_lp = "institutional_lp"
    custom = "custom"


class DealScenarioCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    preset: Optional[str] = None
    model_settings: ModelSettings


class DealScenarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    deal_id: str
    name: str
    preset: Optional[str]
    model_settings: Dict[str, Any]
    result_cache: Optional[Dict[str, Any]]
    proforma_hash: Optional[str]
    created_at: datetime
