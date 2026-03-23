from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from supabase import Client

from app.api.dependencies import get_current_user, get_supabase, User
from app.models.profile import CompanyProfileUpdate, CompanyProfileResponse
from app.core.config import settings

router = APIRouter(
    prefix="/api/v1/profile",
    tags=["profile"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=Optional[CompanyProfileResponse])
async def get_profile(
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Get the current user's company profile. Returns null if none exists."""
    result = supabase.table("company_profiles").select("*").eq("user_id", user.id).execute()
    if not result.data:
        return None
    row = result.data[0]
    return CompanyProfileResponse(
        id=row["id"],
        user_id=row["user_id"],
        company_name=row.get("company_name"),
        logo_url=row.get("logo_url"),
        phone=row.get("phone"),
        email=row.get("email"),
        website=row.get("website"),
        tagline=row.get("tagline"),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


@router.put("", response_model=CompanyProfileResponse)
async def upsert_profile(
    payload: CompanyProfileUpdate,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Create or update the user's company profile."""
    db_payload = {
        "user_id": user.id,
        **{k: v for k, v in payload.model_dump().items() if v is not None},
    }
    result = supabase.table("company_profiles").upsert(
        db_payload, on_conflict="user_id"
    ).execute()

    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to save profile")

    row = result.data[0]
    return CompanyProfileResponse(
        id=row["id"],
        user_id=row["user_id"],
        company_name=row.get("company_name"),
        logo_url=row.get("logo_url"),
        phone=row.get("phone"),
        email=row.get("email"),
        website=row.get("website"),
        tagline=row.get("tagline"),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


@router.post("/logo")
async def upload_logo(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    """Upload a company logo. Stores in Supabase Storage, saves URL to profile."""
    # Validate content type
    allowed = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid file type. Allowed: {', '.join(allowed)}")

    # Read and validate size (2MB max)
    data = await file.read()
    if len(data) > 2 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Logo must be under 2MB")

    # Determine extension
    ext_map = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
    ext = ext_map[file.content_type]
    storage_path = f"{user.id}/logo.{ext}"

    # Upload to Supabase Storage
    try:
        supabase.storage.from_("company-logos").upload(
            storage_path,
            data,
            {"content-type": file.content_type, "upsert": "true"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Logo upload failed: {str(e)}")

    # Build public URL
    logo_url = f"{settings.SUPABASE_URL}/storage/v1/object/public/company-logos/{storage_path}"

    # Upsert logo_url into company_profiles
    supabase.table("company_profiles").upsert(
        {"user_id": user.id, "logo_url": logo_url},
        on_conflict="user_id",
    ).execute()

    return {"logo_url": logo_url}
