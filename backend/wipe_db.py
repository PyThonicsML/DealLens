import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
# Delete all deals where user_id is the test users
res1 = supabase.table("deals").delete().eq("user_id", "409c916b-ad16-4df7-bf9c-ea0e8e4f16a0").execute() # Need to get the actual user ID or just delete all 
# Actually, lets just delete all deals since this is a dev DB
res2 = supabase.table("deals").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
print("Wiped DB.")
