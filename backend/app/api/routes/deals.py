import logging
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

from app.api.dependencies import get_current_user, get_supabase, User
from supabase import Client
from app.models.deal import DealCreate, DealResponse
from app.models.workspace import (
    DealDocumentResponse, DealNoteCreate, DealNoteResponse,
    OMExtractionResponse, PhotoUploadResponse, PhotoDeleteResponse, SignedUrlResponse,
)
from app.models.scenario import DealScenarioCreate, DealScenarioResponse
from app.models.monte_carlo import MonteCarloRequest
from app.core.rate_limit import limiter
from app.core.config import settings
from app.services.cash_flow import calculate_cash_flow_statement
from app.services.viability import viability_flags
from app.services.om_extractor import extract_from_om


def _apply_waterfall_if_needed(model, res: dict) -> dict:
    """Apply multi-tier waterfall post-processing for refi + fix-flip deals.
    Ground-Up/Value-Add waterfall is handled inside the orchestrator."""
    from app.models.proforma import DealType, DEFAULT_WATERFALL_TIERS

    ms = model.model_settings
    if ms is None or ms.waterfall_mode != "multi_tier":
        return res

    # Ground-up / value-add already handle waterfall in orchestrator
    if model.deal_type not in (DealType.refinance, DealType.fix_and_flip):
        return res

    from app.services.waterfall import (
        WaterfallConfig, WaterfallTier, calculate_waterfall,
        build_refi_equity_cf, build_fixflip_equity_cf,
    )

    tiers_raw = ms.waterfall_tiers or DEFAULT_WATERFALL_TIERS
    tiers = [WaterfallTier(irr_hurdle=t.irr_hurdle, gp_promote_pct=t.gp_promote_pct) for t in tiers_raw]

    if model.deal_type == DealType.refinance:
        gp_eq = ms.gp_equity_share if ms.gp_equity_share is not None else 0.10
        lp_eq = ms.lp_equity_share if ms.lp_equity_share is not None else 0.90
        dates, cfs = build_refi_equity_cf(res)
    else:
        partnership = model.fix_and_flip.partnership
        gp_eq = ms.gp_equity_share if ms.gp_equity_share is not None else partnership.sponsor_ownership_percent
        lp_eq = ms.lp_equity_share if ms.lp_equity_share is not None else partnership.lp_ownership_percent
        dates, cfs = build_fixflip_equity_cf(res)

    wf_config = WaterfallConfig(
        tiers=tiers, gp_equity_share=gp_eq, lp_equity_share=lp_eq,
        gp_catchup=ms.gp_catchup, residual_gp_promote_pct=ms.residual_gp_promote_pct,
    )
    wf_result = calculate_waterfall(dates, cfs, wf_config)
    res["waterfall_breakdown"] = wf_result.model_dump()
    return res


router = APIRouter(
    prefix="/api/v1/deals",
    tags=["deals"],
    dependencies=[Depends(get_current_user)]
)

@router.post("/extract-om", response_model=OMExtractionResponse)
@limiter.limit("10/minute")
async def extract_om(
    request: Request,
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
    if len(pdf_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 25MB limit.")

    try:
        result = await extract_from_om(pdf_bytes, deal_type, api_key)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"OM extraction failed: {e}", exc_info=True)
        raise HTTPException(status_code=503, detail="AI extraction is temporarily unavailable. Please try again or enter deal details manually.")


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

    deals = []
    for row in result.data:
        try:
            deals.append(DealResponse(
                id=row["deal_id"],
                user_id=row["user_id"],
                status=row.get("status", "active"),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                name=row["title"],
                description=None,
                proforma_data=row["proforma_data"]
            ))
        except Exception as e:
            logger.warning(f"Skipping deal {row.get('deal_id')}: invalid proforma_data — {e}")
    return deals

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

@router.patch("/{deal_id}/model-settings", response_model=Dict[str, Any])
async def update_model_settings(
    deal_id: str,
    payload: Dict[str, Any],
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Update a deal's model_settings inside proforma_data. Used by Apply-to-Deal."""
    from app.models.proforma import ModelSettings

    # Validate the incoming settings
    try:
        validated = ModelSettings(**payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid model settings: {str(e)}")

    # Fetch current deal
    result = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).eq("status", "active").execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    proforma = result.data[0]["proforma_data"]
    proforma["model_settings"] = validated.model_dump()

    # Update in DB
    supabase.table("deals").update({
        "proforma_data": proforma,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).eq("deal_id", deal_id).execute()

    return {"status": "success", "model_settings": validated.model_dump()}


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

    # Input validation — block on hard errors, pass warnings through
    from app.services.input_validator import validate_inputs
    validation = validate_inputs(model)
    if validation["errors"]:
        raise HTTPException(status_code=422, detail={
            "message": f"{len(validation['errors'])} validation error(s) found",
            "errors": validation["errors"],
            "warnings": validation["warnings"],
        })

    try:
        # Thread model_settings from ProformaModel to sub-engine inputs
        if model.model_settings is not None:
            if model.refinance is not None and model.refinance.model_settings is None:
                model.refinance.model_settings = model.model_settings
            if model.fix_and_flip is not None and model.fix_and_flip.model_settings is None:
                model.fix_and_flip.model_settings = model.model_settings

        if model.deal_type == DealType.refinance:
            res = build_refinance_proforma(model.refinance)
        elif model.deal_type == DealType.fix_and_flip:
            res = build_fix_and_flip_proforma(model.fix_and_flip)
        else:
            # ground_up and value_add use the existing orchestrator
            res = build_120_month_cash_flow(model)

        # Apply multi-tier waterfall for refi + fix-flip (ground-up handled in orchestrator)
        res = _apply_waterfall_if_needed(model, res)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Calculation engine failed: {str(e)}")
    
    # Optional logic: log to audit_log
    audit_warning = False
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
        audit_warning = True
        logger.warning(f"Audit log insert failed for deal {deal_id}: {type(e).__name__}: {e}", exc_info=True)

    # Cross-validation — prove the engine's math is correct
    from app.services.output_validator import validate_outputs, flag_unusual_outputs
    cross_validation = validate_outputs(res, model.deal_type.value)
    output_flags = flag_unusual_outputs(res, model.deal_type.value)

    # Hash proforma for scenario staleness tracking
    import hashlib as _hashlib
    import json as _json
    proforma_hash = _hashlib.md5(_json.dumps(proforma, sort_keys=True, default=str).encode()).hexdigest()

    response = {
        "status": "success",
        "message": "Orchestrator fired securely on DB payload.",
        "deal_id": deal_id,
        "data": res,
        "warnings": validation["warnings"] if validation["warnings"] else None,
        "cross_validation": cross_validation,
        "output_flags": output_flags if output_flags else None,
        "proforma_hash": proforma_hash,
    }
    if audit_warning:
        response["audit_warning"] = True
    return response


@router.post("/{deal_id}/export-excel")
@limiter.limit("5/minute")
async def export_excel_proforma(
    request: Request,
    deal_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Generate an editable Excel workbook for a Ground-Up deal.

    Returns a StreamingResponse with the .xlsx buffer. Methodology toggles
    are frozen at export time — to change a toggle, the analyst re-exports.
    Phase 1: Ground-Up only; other deal types return 400.
    """
    from app.models.proforma import DealType, ProformaModel
    from app.services.excel_export.generator import generate_workbook
    from app.services.orchestrator import build_120_month_cash_flow

    result = (
        supabase.table("deals")
        .select("proforma_data, title")
        .eq("deal_id", deal_id)
        .eq("status", "active")
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found or unauthorized")

    row = result.data[0]
    proforma = row["proforma_data"]

    try:
        model = ProformaModel(**proforma)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid proforma data: {str(e)}")

    supported = (
        DealType.ground_up,
        DealType.value_add,
        DealType.refinance,
        DealType.fix_and_flip,
    )
    if model.deal_type not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"Excel export not yet supported for '{model.deal_type.value}'",
        )

    try:
        if model.deal_type == DealType.refinance:
            from app.services.refinance_engine import build_refinance_proforma
            engine_result = build_refinance_proforma(model.refinance)
        elif model.deal_type == DealType.fix_and_flip:
            from app.services.fix_and_flip_engine import build_fix_and_flip_proforma
            engine_result = build_fix_and_flip_proforma(model.fix_and_flip)
        else:
            engine_result = build_120_month_cash_flow(model)
        engine_result = _apply_waterfall_if_needed(model, engine_result)
        buffer = generate_workbook(model, engine_result)
    except Exception as e:
        logger.exception(f"Excel export failed for deal {deal_id}")
        raise HTTPException(status_code=500, detail=f"Excel generation failed: {str(e)}")

    title = (row.get("title") or "deal").replace(" ", "_").replace("/", "_")
    filename = f"{title}_DealLens_{datetime.now().strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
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

        if model.deal_type in (DealType.refinance, DealType.fix_and_flip, DealType.existing_cashflow):
            return {
                "status": "success",
                "viability_passed": None,
                "message": f"Viability analysis not applicable to {model.deal_type.value} deals."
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
        logger.error(f"Viability calculation failed for deal {deal_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Viability calculation failed. Please try again.")

@router.post("/{deal_id}/monte-carlo", response_model=Dict[str, Any])
@limiter.limit("5/minute")
async def monte_carlo_analysis(
    request: Request,
    deal_id: str,
    payload: MonteCarloRequest,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Run Monte Carlo simulation — randomize inputs N times, return IRR/EM distributions."""
    from app.models.proforma import DealType
    from app.services.monte_carlo import run_monte_carlo

    result = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).eq("status", "active").execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    proforma = result.data[0]["proforma_data"]

    try:
        return run_monte_carlo(proforma, payload)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Monte Carlo failed for deal {deal_id}: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Monte Carlo simulation failed: {str(e)}")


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
        logger.warning(f"Audit log insert failed for deal {deal_id}: {type(e).__name__}: {e}", exc_info=True)
        return Response(status_code=204, headers={"X-Audit-Warning": "true"})

    return None


@router.post("/{deal_id}/photos", response_model=PhotoUploadResponse)
@limiter.limit("10/minute")
async def upload_deal_photo(
    request: Request,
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
    if len(contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 25MB limit.")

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


@router.delete("/{deal_id}/photos", response_model=PhotoDeleteResponse)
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


# --- DOCUMENTS ---

ALLOWED_DOCUMENT_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "image/jpeg",
    "image/png",
}
MAX_DOCUMENT_SIZE = 25 * 1024 * 1024  # 25 MB
MAX_UPLOAD_SIZE = 25 * 1024 * 1024    # 25 MB (shared limit for PDFs, photos)


@router.post("/{deal_id}/documents", response_model=DealDocumentResponse, status_code=201)
async def upload_deal_document(
    deal_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Upload a document for a deal. Stores in deal-documents bucket and records metadata."""
    deal = supabase.table("deals").select("deal_id").eq("deal_id", deal_id).eq("status", "active").execute()
    if not deal.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    if file.content_type not in ALLOWED_DOCUMENT_TYPES:
        raise HTTPException(status_code=400, detail="File type not allowed. Accepted: PDF, DOC, DOCX, XLS, XLSX, JPG, PNG.")

    contents = await file.read()
    if len(contents) > MAX_DOCUMENT_SIZE:
        raise HTTPException(status_code=400, detail="File exceeds 25MB limit")

    ext = file.filename.split(".")[-1] if file.filename and "." in file.filename else "bin"
    storage_path = f"{user.id}/{deal_id}/{uuid.uuid4().hex}.{ext}"

    supabase.storage.from_("deal-documents").upload(
        storage_path, contents,
        file_options={"content-type": file.content_type, "upsert": "true"},
    )

    row = supabase.table("deal_documents").insert({
        "deal_id": deal_id,
        "user_id": user.id,
        "filename": file.filename or f"document.{ext}",
        "file_type": file.content_type,
        "file_size": len(contents),
        "storage_path": storage_path,
    }).execute()

    if not row.data:
        raise HTTPException(status_code=500, detail="Failed to record document metadata")

    d = row.data[0]
    return DealDocumentResponse(**d)


@router.get("/{deal_id}/documents", response_model=List[DealDocumentResponse])
async def list_deal_documents(
    deal_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """List all documents for a deal, ordered by upload date desc."""
    result = supabase.table("deal_documents") \
        .select("*") \
        .eq("deal_id", deal_id) \
        .order("uploaded_at", desc=True) \
        .execute()
    return [DealDocumentResponse(**r) for r in result.data]


@router.get("/{deal_id}/documents/{document_id}/url", response_model=SignedUrlResponse)
async def get_document_url(
    deal_id: str,
    document_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Returns a short-lived signed URL for document download."""
    doc = supabase.table("deal_documents") \
        .select("storage_path") \
        .eq("id", document_id) \
        .eq("deal_id", deal_id) \
        .execute()
    if not doc.data:
        raise HTTPException(status_code=404, detail="Document not found")

    storage_path = doc.data[0]["storage_path"]
    try:
        result = supabase.storage.from_("deal-documents").create_signed_url(
            storage_path, expires_in=300
        )
        return {"url": result["signedURL"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not generate download URL: {e}")


@router.delete("/{deal_id}/documents/{document_id}", status_code=204)
async def delete_deal_document(
    deal_id: str,
    document_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Delete a document — removes from storage and metadata table."""
    doc = supabase.table("deal_documents") \
        .select("storage_path") \
        .eq("id", document_id) \
        .eq("deal_id", deal_id) \
        .execute()
    if not doc.data:
        raise HTTPException(status_code=404, detail="Document not found")

    storage_path = doc.data[0]["storage_path"]
    storage_warning = False
    try:
        supabase.storage.from_("deal-documents").remove([storage_path])
    except Exception as e:
        storage_warning = True
        logger.warning(f"Storage delete failed for {storage_path}: {type(e).__name__}: {e}", exc_info=True)

    supabase.table("deal_documents").delete().eq("id", document_id).eq("deal_id", deal_id).execute()
    if storage_warning:
        return Response(status_code=204, headers={"X-Audit-Warning": "true"})
    return None


# --- NOTES ---

@router.post("/{deal_id}/notes", response_model=DealNoteResponse, status_code=201)
@limiter.limit("10/minute")
async def create_deal_note(
    request: Request,
    deal_id: str,
    payload: DealNoteCreate,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Create a plain-text note for a deal."""
    deal = supabase.table("deals").select("deal_id").eq("deal_id", deal_id).eq("status", "active").execute()
    if not deal.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Note content cannot be empty")

    row = supabase.table("deal_notes").insert({
        "deal_id": deal_id,
        "user_id": user.id,
        "content": payload.content.strip(),
    }).execute()

    if not row.data:
        raise HTTPException(status_code=500, detail="Failed to create note")

    return DealNoteResponse(**row.data[0])


@router.get("/{deal_id}/notes", response_model=List[DealNoteResponse])
async def list_deal_notes(
    deal_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """List all notes for a deal, newest first."""
    result = supabase.table("deal_notes") \
        .select("*") \
        .eq("deal_id", deal_id) \
        .order("created_at", desc=True) \
        .execute()
    return [DealNoteResponse(**r) for r in result.data]


@router.put("/{deal_id}/notes/{note_id}", response_model=DealNoteResponse)
async def update_deal_note(
    deal_id: str,
    note_id: str,
    payload: DealNoteCreate,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Update a note's content."""
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Note content cannot be empty")

    result = supabase.table("deal_notes") \
        .update({"content": payload.content.strip()}) \
        .eq("id", note_id) \
        .eq("deal_id", deal_id) \
        .execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Note not found")
    return DealNoteResponse(**result.data[0])


@router.delete("/{deal_id}/notes/{note_id}", status_code=204)
async def delete_deal_note(
    deal_id: str,
    note_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Delete a note."""
    result = supabase.table("deal_notes") \
        .delete() \
        .eq("id", note_id) \
        .eq("deal_id", deal_id) \
        .execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Note not found")
    return None


# --- SCENARIOS ---

MAX_SCENARIOS_PER_DEAL = 3


def _run_scenario_engine(proforma: dict, model_settings_override: dict) -> dict:
    """Run the calculation engine with overridden model_settings. Returns engine result dict."""
    import hashlib
    import json
    from app.models.proforma import ProformaModel, DealType, ModelSettings
    from app.services.orchestrator import build_120_month_cash_flow
    from app.services.refinance_engine import build_refinance_proforma
    from app.services.fix_and_flip_engine import build_fix_and_flip_proforma
    from app.services.input_validator import validate_inputs
    from app.services.output_validator import validate_outputs, flag_unusual_outputs

    # Override model_settings in the proforma before parsing
    proforma_copy = {**proforma, "model_settings": model_settings_override}
    model = ProformaModel(**proforma_copy)

    if model.deal_type == DealType.existing_cashflow:
        raise ValueError(f"Deal type '{model.deal_type.value}' is not yet implemented")

    # Input validation
    validation = validate_inputs(model)
    if validation["errors"]:
        raise ValueError(f"{len(validation['errors'])} validation error(s): {validation['errors']}")

    # Thread model_settings to sub-engines
    if model.model_settings is not None:
        if model.refinance is not None and model.refinance.model_settings is None:
            model.refinance.model_settings = model.model_settings
        if model.fix_and_flip is not None and model.fix_and_flip.model_settings is None:
            model.fix_and_flip.model_settings = model.model_settings

    # Run engine
    if model.deal_type == DealType.refinance:
        res = build_refinance_proforma(model.refinance)
    elif model.deal_type == DealType.fix_and_flip:
        res = build_fix_and_flip_proforma(model.fix_and_flip)
    else:
        res = build_120_month_cash_flow(model)

    res = _apply_waterfall_if_needed(model, res)

    # Cross-validation + output flags
    cross_validation = validate_outputs(res, model.deal_type.value)
    output_flags = flag_unusual_outputs(res, model.deal_type.value)

    # Hash proforma for staleness tracking
    proforma_hash = hashlib.md5(json.dumps(proforma, sort_keys=True, default=str).encode()).hexdigest()

    return {
        "data": res,
        "warnings": validation["warnings"] if validation["warnings"] else None,
        "cross_validation": cross_validation,
        "output_flags": output_flags if output_flags else None,
        "proforma_hash": proforma_hash,
    }


@router.post("/{deal_id}/scenarios", response_model=DealScenarioResponse, status_code=201)
@limiter.limit("10/minute")
async def create_deal_scenario(
    request: Request,
    deal_id: str,
    payload: DealScenarioCreate,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Create a scenario: run the engine with overridden model_settings and cache the result."""
    # Verify deal exists
    deal = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).eq("status", "active").execute()
    if not deal.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Enforce scenario limit
    existing = supabase.table("deal_scenarios").select("id").eq("deal_id", deal_id).execute()
    if len(existing.data) >= MAX_SCENARIOS_PER_DEAL:
        raise HTTPException(status_code=409, detail=f"Maximum {MAX_SCENARIOS_PER_DEAL} scenarios per deal")

    proforma = deal.data[0]["proforma_data"]
    settings_dict = payload.model_settings.model_dump()

    try:
        engine_result = _run_scenario_engine(proforma, settings_dict)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Scenario engine failed for deal {deal_id}: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Calculation engine failed: {str(e)}")

    row = supabase.table("deal_scenarios").insert({
        "deal_id": deal_id,
        "user_id": user.id,
        "name": payload.name,
        "preset": payload.preset,
        "model_settings": settings_dict,
        "result_cache": engine_result["data"],
        "proforma_hash": engine_result["proforma_hash"],
    }).execute()

    return DealScenarioResponse(**row.data[0])


@router.get("/{deal_id}/scenarios", response_model=List[DealScenarioResponse])
async def list_deal_scenarios(
    deal_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """List all scenarios for a deal, sorted by creation date."""
    result = supabase.table("deal_scenarios") \
        .select("*") \
        .eq("deal_id", deal_id) \
        .order("created_at", desc=False) \
        .execute()
    return [DealScenarioResponse(**r) for r in result.data]


@router.post("/{deal_id}/scenarios/{scenario_id}/recalculate", response_model=DealScenarioResponse)
@limiter.limit("10/minute")
async def recalculate_scenario(
    request: Request,
    deal_id: str,
    scenario_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Re-run the engine with the scenario's stored model_settings against current proforma_data."""
    # Get current proforma
    deal = supabase.table("deals").select("proforma_data").eq("deal_id", deal_id).eq("status", "active").execute()
    if not deal.data:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Get scenario
    scenario = supabase.table("deal_scenarios").select("*").eq("id", scenario_id).eq("deal_id", deal_id).execute()
    if not scenario.data:
        raise HTTPException(status_code=404, detail="Scenario not found")

    proforma = deal.data[0]["proforma_data"]
    settings_dict = scenario.data[0]["model_settings"]

    try:
        engine_result = _run_scenario_engine(proforma, settings_dict)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Scenario recalculate failed for {scenario_id}: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Calculation engine failed: {str(e)}")

    updated = supabase.table("deal_scenarios").update({
        "result_cache": engine_result["data"],
        "proforma_hash": engine_result["proforma_hash"],
    }).eq("id", scenario_id).execute()

    return DealScenarioResponse(**updated.data[0])


@router.delete("/{deal_id}/scenarios/{scenario_id}", status_code=204)
async def delete_deal_scenario(
    deal_id: str,
    scenario_id: str,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Delete a scenario."""
    result = supabase.table("deal_scenarios") \
        .delete() \
        .eq("id", scenario_id) \
        .eq("deal_id", deal_id) \
        .execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return None
