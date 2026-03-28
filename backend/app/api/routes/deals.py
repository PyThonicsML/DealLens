import logging
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

from app.api.dependencies import get_current_user, get_supabase, User
from supabase import Client
from app.models.deal import DealCreate, DealResponse
from app.core.rate_limit import limiter
from app.core.config import settings
from app.services.cash_flow import calculate_cash_flow_statement
from app.services.viability import viability_flags
from app.services.om_extractor import extract_from_om

router = APIRouter(
    prefix="/api/v1/deals",
    tags=["deals"],
    dependencies=[Depends(get_current_user)]
)

@router.post("/extract-om")
async def extract_om(
    file: UploadFile = File(...),
    deal_type: str = Form("ground_up"),
    user: User = Depends(get_current_user),
):
    """Extract data from an Offering Memorandum PDF using AI."""
    if not file.content_type or file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="File must be a PDF")

    api_key = settings.OPENROUTER_API_KEY
    if not api_key:
        raise HTTPException(status_code=500, detail="AI extraction not configured")

    pdf_bytes = await file.read()

    try:
        result = await extract_from_om(pdf_bytes, deal_type, api_key)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"OM extraction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@router.post("", response_model=DealResponse, status_code=201)
async def create_deal(
    payload: DealCreate, 
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase)
):
    """Creates a new deal attached to the user in Supabase. Returns complete DealResponse mapping."""
    db_payload = {
        "user_id": user.id,
        "title": payload.name,
        "proforma_data": payload.proforma_data.model_dump(mode='json')
    }
    
    # RLS enforces user_id matching auth.uid() automatically thanks to injected JWT
    result = supabase.table("deals").insert(db_payload).execute()
    
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create deal")
        
    created_deal = result.data[0]
    
    return DealResponse(
        id=created_deal["deal_id"],
        user_id=created_deal["user_id"],
        created_at=created_deal["created_at"],
        updated_at=created_deal["updated_at"],
        name=created_deal["title"],
        description=None,
        proforma_data=created_deal["proforma_data"]
    )

@router.get("", response_model=List[DealResponse])
async def list_deals(
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase)
):
    """Lists all standard deals where user_id matches the authenticated user."""
    # The JWT auth context inherently filters deals because RLS ONLY allows picking rows with matching user_id
    result = supabase.table("deals").select("*").neq("status", "deleted").execute()

    return [
        DealResponse(
            id=row["deal_id"],
            user_id=row["user_id"],
            status=row.get("status", "active"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            name=row["title"],
            description=None,
            proforma_data=row["proforma_data"]
        ) for row in result.data
    ]

@router.get("/{deal_id}", response_model=DealResponse)
async def get_deal(
    deal_id: str, 
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase)
):
    """Retrieves a specific deal by ID, bounded by RLS."""
    result = supabase.table("deals").select("*").eq("deal_id", deal_id).eq("status", "active").execute()
    
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found")
        
    row = result.data[0]
    return DealResponse(
        id=row["deal_id"],
        user_id=row["user_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        name=row["title"],
        description=None,
        proforma_data=row["proforma_data"]
    )

@router.post("/{deal_id}/calculate", response_model=Dict[str, Any])
@limiter.limit("10/minute")
async def calculate_deal(
    request: Request, 
    deal_id: str, 
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase)
):
    """
    Pulls the deal proforma_data from DB across RLS boundaries.
    Runs the full Python 10-Yr Cash Flow Orchestrator on-demand.
    Returns comprehensive dynamic JSON.
    """
    result = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).eq("status", "active").execute()
    
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found or unauthorized")
        
    proforma = result.data[0]["proforma_data"]
    
    from app.models.proforma import ProformaModel, DealType
    from app.services.orchestrator import build_120_month_cash_flow
    from app.services.refinance_engine import build_refinance_proforma
    from app.services.fix_and_flip_engine import build_fix_and_flip_proforma

    try:
        model = ProformaModel(**proforma)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid proforma data: {str(e)}")

    if model.deal_type == DealType.existing_cashflow:
        raise HTTPException(status_code=501, detail=f"Deal type '{model.deal_type.value}' is not yet implemented")

    try:
        if model.deal_type == DealType.refinance:
            res = build_refinance_proforma(model.refinance)
        elif model.deal_type == DealType.fix_and_flip:
            res = build_fix_and_flip_proforma(model.fix_and_flip)
        else:
            # ground_up and value_add use the existing orchestrator
            res = build_120_month_cash_flow(model)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Calculation engine failed: {str(e)}")
    
    # Optional logic: log to audit_log
    try:
        audit_payload = {
            "user_id": user.id,
            "deal_id": deal_id,
            "action": "calculate",
            "input_hash": "stub_hash",
            "output_hash": "stub_hash"
        }
        supabase.table("audit_log").insert(audit_payload).execute()
    except Exception as e:
        logger.warning(f"Audit log insert failed for deal {deal_id}: {e}")

    return {
        "status": "success", 
        "message": "Orchestrator fired securely on DB payload.",
        "deal_id": deal_id,
        "data": res
    }

@router.get("/{deal_id}/viability", response_model=Dict[str, Any])
async def deal_viability(
    deal_id: str, 
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase)
):
    """Fast endpoint: Retrieves basic deal inputs and returns ONLY the viability flags."""
    result = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).eq("status", "active").execute()
    
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found")
        
    proforma = result.data[0]["proforma_data"]

    from app.models.proforma import ProformaModel, DealType
    from app.services.orchestrator import build_120_month_cash_flow

    try:
        model = ProformaModel(**proforma)

        if model.deal_type == DealType.refinance:
            return {
                "status": "success",
                "viability_passed": None,
                "message": "Viability analysis not applicable to refinance deals."
            }

        engine_res = build_120_month_cash_flow(model)

        stabilized_noi = engine_res.get("base_noi", 0.0)
        total_budget = engine_res.get("total_development_budget", 0.0)
        exit_cap_rate = model.dashboard.exit_cap_rate

        build_to_cap_rate = stabilized_noi / total_budget if total_budget > 0 else 0.0
        flags = viability_flags(build_to_cap_rate, exit_cap_rate)

        return {
            "status": "success",
            "viability_passed": flags["is_viable"],
            "flags": flags["flags"],
            "message": "Viability computed from engine output."
        }
    except Exception as e:
        logger.warning(f"Viability calculation failed for deal {deal_id}: {e}")
        return {
            "status": "error",
            "viability_passed": None,
            "message": f"Viability calculation failed: {str(e)}"
        }

@router.delete("/{deal_id}", status_code=204)
async def delete_deal(
    deal_id: str, 
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase)
):
    """Soft deletes the deal. Enforces logic constraint over mapping."""
    # We apply a soft delete. The database blocks physical DELETE actions completely 
    # to protect historical cascade integrity. We update 'status' = 'deleted'.
    # RLS enforces the user_id constraint identically out-of-the-box.
    result = supabase.table("deals").update({"status": "deleted"}).eq("deal_id", deal_id).execute()
    
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found or unauthorized")
        
    try:
        audit_payload = {
            "user_id": user.id,
            "deal_id": deal_id,
            "action": "delete"
        }
        supabase.table("audit_log").insert(audit_payload).execute()
    except Exception as e:
        logger.warning(f"Audit log insert failed for deal {deal_id}: {e}")

    return None


@router.post("/{deal_id}/photos")
async def upload_deal_photo(
    deal_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Upload a property photo for a deal. Stores in Supabase storage and appends URL to proforma_data.property_images."""
    # Verify deal belongs to user (RLS enforces ownership)
    deal = supabase.table("deals").select("deal_id").eq("deal_id", deal_id).eq("status", "active").execute()
    if not deal.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Validate image
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    # Enforce 10-image limit
    deal_check = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).execute()
    existing_images = (deal_check.data[0]["proforma_data"] or {}).get("property_images", []) if deal_check.data else []
    if len(existing_images) >= 10:
        raise HTTPException(status_code=400, detail="Maximum 10 images per deal. Delete an existing image to upload a new one.")

    # Upload to Supabase storage
    ext = file.filename.split(".")[-1] if file.filename and "." in file.filename else "jpg"
    path = f"{user.id}/{deal_id}/{uuid.uuid4().hex}.{ext}"
    contents = await file.read()

    supabase.storage.from_("property-photos").upload(
        path, contents,
        file_options={"content-type": file.content_type, "upsert": "true"},
    )

    public_url = supabase.storage.from_("property-photos").get_public_url(path)

    # Store URL in deal's proforma_data.property_images array
    deal_data = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).execute()
    proforma = deal_data.data[0]["proforma_data"] or {}
    images = proforma.get("property_images", [])
    images.append(public_url)
    proforma["property_images"] = images

    supabase.table("deals").update({"proforma_data": proforma}).eq("deal_id", deal_id).execute()

    return {"url": public_url, "total_images": len(images)}


@router.delete("/{deal_id}/photos")
async def delete_deal_photo(
    deal_id: str,
    url: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Remove a photo URL from a deal's proforma_data.property_images array."""
    deal_data = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).eq("status", "active").execute()
    if not deal_data.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    proforma = deal_data.data[0]["proforma_data"] or {}
    images = proforma.get("property_images", [])
    images = [img for img in images if img != url]
    proforma["property_images"] = images

    supabase.table("deals").update({"proforma_data": proforma}).eq("deal_id", deal_id).execute()

    return {"deleted": True, "remaining": len(images)}
