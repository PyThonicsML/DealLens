import os
from dotenv import load_dotenv
from supabase import create_client
from app.core.config import settings

supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
res = supabase.auth.sign_in_with_password({"email": "user1@deallens.com", "password": "Password123!"})
token = res.session.access_token

auth_client = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
auth_client.postgrest.auth(token)
response = auth_client.table("deals").select("deal_id, proforma_data").execute()

for d in response.data:
    print(d["deal_id"])
    if "financing_cost_upfront_ratio" not in d["proforma_data"]["dashboard"]["budget"]:
        print("MISSING financing_cost_upfront_ratio in deal", d["deal_id"])
