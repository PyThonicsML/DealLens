import os
import requests
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")
API_BASE_URL = "http://localhost:8001/api/v1"

def clear_user(email):
    supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    auth_resp = supabase.auth.sign_in_with_password({"email": email, "password": "Password123!"} if email == "user1@deallens.com" else {"email": email, "password": "TestPassword123!"})
    token = auth_resp.session.access_token
    headers = {"Authorization": f"Bearer {token}"}
    
    # Get all deals
    get_resp = requests.get(f"{API_BASE_URL}/deals", headers=headers)
    if get_resp.status_code == 200:
        deals = get_resp.json()
        for d in deals:
            deal_id = d.get("id")
            if deal_id:
                requests.delete(f"{API_BASE_URL}/deals/{deal_id}", headers=headers)
                print(f"Deleted {deal_id} for {email}")

clear_user("user1@deallens.com")
clear_user("userA@deallens.com")
print("Done clearing DB")
