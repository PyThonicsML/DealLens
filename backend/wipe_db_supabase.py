import os
from dotenv import load_dotenv
from supabase import create_client
from app.core.config import settings

def soft_delete_stale(email, password):
    supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    res = supabase.auth.sign_in_with_password({"email": email, "password": password})
    token = res.session.access_token
    
    auth_client = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    auth_client.postgrest.auth(token)
    
    response = auth_client.table("deals").select("deal_id").execute()
    deals = response.data
    
    for d in deals:
        deal_id = d["deal_id"]
        # Soft delete by setting status to 'deleted'
        update_res = auth_client.table("deals").update({"status": "deleted"}).eq("deal_id", deal_id).execute()
        if len(update_res.data) > 0:
            print(f"Soft deleted {deal_id}")
        else:
            print(f"Failed to soft delete {deal_id}")

soft_delete_stale("user1@deallens.com", "Password123!")
soft_delete_stale("userA@deallens.com", "TestPassword123!")
print("Finished soft wiping old deals.")
