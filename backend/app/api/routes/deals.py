import logging
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

from app.api.dependencies import get_current_user, get_supabase, User
from supabase import Client
from app.models.deal import DealCreate, DealResponse
from app.core.rate_limit import limiter
from app.services.cash_flow import calculate_cash_flow_statement
from app.services.viability import viability_flags

router = APIRouter(
    prefix="/api/v1/deals",
    tags=["deals"],
    dependencies=[Depends(get_current_user)]
)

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

    try:
        model = ProformaModel(**proforma)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid proforma data: {str(e)}")

    if model.deal_type in (DealType.fix_and_flip, DealType.existing_cashflow):
        raise HTTPException(status_code=501, detail=f"Deal type '{model.deal_type.value}' is not yet implemented")

    try:
        if model.deal_type == DealType.refinance:
            res = build_refinance_proforma(model.refinance)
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

@router.post("/{deal_id}/export-pdf")
@limiter.limit("5/minute")
async def export_pdf(
    request: Request,
    deal_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Generate a one-page lender-ready PDF proforma memo."""
    # 1. Fetch deal
    result = supabase.table("deals").select("*").eq("deal_id", deal_id).eq("status", "active").execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found")
    row = result.data[0]

    # 2. Run engine
    from app.models.proforma import ProformaModel, DealType
    from app.services.orchestrator import build_120_month_cash_flow
    from app.services.refinance_engine import build_refinance_proforma
    from app.services import pdf_service

    model = ProformaModel(**row["proforma_data"])

    if model.deal_type == DealType.refinance:
        engine_output = build_refinance_proforma(model.refinance)
    elif model.deal_type in (DealType.ground_up, DealType.value_add):
        engine_output = build_120_month_cash_flow(model)
    else:
        raise HTTPException(status_code=501, detail=f"PDF export not supported for deal type '{model.deal_type.value}'")

    # 3. Fetch company profile (graceful fallback)
    try:
        profile_result = supabase.table("company_profiles").select("*").eq("user_id", user.id).execute()
        company_profile = profile_result.data[0] if profile_result.data else None
    except Exception:
        company_profile = None

    # 4. Build PDF
    if model.deal_type == DealType.refinance:
        pdf_buf = pdf_service.build_refinance_pdf(engine_output, model, company_profile)
    else:
        pdf_buf = pdf_service.build_ground_up_pdf(engine_output, model, company_profile)

    safe_name = row["title"].replace(" ", "_").replace("/", "-")
    return StreamingResponse(
        pdf_buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_proforma.pdf"'},
    )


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
