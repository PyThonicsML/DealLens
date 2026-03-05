import os
import requests
import json
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
res = supabase.auth.sign_in_with_password({"email": "user1@deallens.com", "password": "Password123!"})
token = res.session.access_token

url = "http://localhost:8001/api/v1/deals/0e540a31-8e24-4bbd-b463-099c6717592d/calculate"
headers = {"Authorization": f"Bearer {token}"}
resp = requests.post(url, headers=headers)
print(json.dumps(resp.json(), indent=2))
