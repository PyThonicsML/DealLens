import os
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from supabase import create_client

client = TestClient(app)
supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)

def clear_user(email, password):
    res = supabase.auth.sign_in_with_password({"email": email, "password": password})
    token = res.session.access_token
    headers = {"Authorization": f"Bearer {token}"}
    
    get_resp = client.get("/api/v1/deals", headers=headers)
    if get_resp.status_code == 200:
        deals = get_resp.json()
        for d in deals:
            deal_id = d.get("id")
            client.delete(f"/api/v1/deals/{deal_id}", headers=headers)
            print(f"Deleted {deal_id} for {email}")

clear_user("user1@deallens.com", "Password123!")
clear_user("userA@deallens.com", "TestPassword123!")
print("Wiped integration deals.")
