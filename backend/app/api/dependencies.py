from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from pydantic import BaseModel
from supabase import create_client, Client
from app.core.config import settings

security = HTTPBearer()

class User(BaseModel):
    id: str
    email: str
    role: str

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """
    Decodes the Supabase JWT using the HS256 algorithm and the SUPABASE_JWT_SECRET.
    Returns a User object or throws a 401 Unauthorized.
    """
    try:
        token = credentials.credentials
        
        # Supabase uses HS256 — verify signature and audience against the real JWT secret
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
            options={"verify_signature": True, "verify_aud": True}
        )
        
        # Extract user data from the Supabase JWT payload
        user_id = payload.get("sub")
        email = payload.get("email", "")
        role = payload.get("role", "authenticated")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        return User(id=user_id, email=email, role=role)
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_supabase(request: Request, credentials: HTTPAuthorizationCredentials = Depends(security)) -> Client:
    """
    Spawns an authenticated Supabase client by passing the active user JWT
    This forces Supabase to apply all RLS policies natively
    """
    token = credentials.credentials
    supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    # Inject JWT to ensure RLS enforces access
    supabase.postgrest.auth(token)
    return supabase
