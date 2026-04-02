from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from supabase import Client
from app.api.dependencies import get_current_user, get_supabase, User
from app.models.profile import CompanyProfileUpdate, CompanyProfileResponse
from app.models.workspace import LogoUploadResponse
import uuid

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
    res = supabase.table("company_profiles").select("*").eq("user_id", user.id).execute()
    if not res.data:
        return None
    return CompanyProfileResponse(**res.data[0])


@router.put("", response_model=CompanyProfileResponse)
async def upsert_profile(
    payload: CompanyProfileUpdate,
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    existing = supabase.table("company_profiles").select("id").eq("user_id", user.id).execute()

    data = {
        "company_name": payload.company_name,
        "logo_url": payload.logo_url,
        "phone": payload.phone,
        "email": payload.email,
        "website": payload.website,
        "address": payload.address,
        "tagline": payload.tagline,
    }

    if existing.data:
        res = (
            supabase.table("company_profiles")
            .update(data)
            .eq("user_id", user.id)
            .execute()
        )
    else:
        data["user_id"] = user.id
        res = supabase.table("company_profiles").insert(data).execute()

    if not res.data:
        raise HTTPException(status_code=500, detail="Failed to save profile")

    return CompanyProfileResponse(**res.data[0])


@router.post("/logo", response_model=LogoUploadResponse)
async def upload_logo(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    supabase: Client = Depends(get_supabase),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    ext = file.filename.split(".")[-1] if file.filename and "." in file.filename else "png"
    path = f"{user.id}/{uuid.uuid4().hex}.{ext}"

    contents = await file.read()
    if len(contents) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File exceeds 25MB limit.")

    supabase.storage.from_("company-logos").upload(
        path,
        contents,
        file_options={"content-type": file.content_type, "upsert": "true"},
    )

    public_url = supabase.storage.from_("company-logos").get_public_url(path)

    return {"logo_url": public_url}
