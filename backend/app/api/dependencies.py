from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from jwt import PyJWKClient
from pydantic import BaseModel
from supabase import create_client, Client
from supabase.lib.client_options import SyncClientOptions
from app.core.config import settings

_client_options = SyncClientOptions(
    postgrest_client_timeout=10,
    storage_client_timeout=20,
)

security = HTTPBearer(auto_error=not settings.DEV_BYPASS_AUTH)

# Cache the JWKS client — fetches public keys from Supabase once and caches them
_jwks_client = PyJWKClient(f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json")

_DEV_USER = None

class User(BaseModel):
    id: str
    email: str
    role: str

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """
    Decodes the Supabase JWT. Supports both ES256 (asymmetric, newer projects)
    and HS256 (symmetric, legacy) depending on the token's algorithm header.
    """
    if settings.DEV_BYPASS_AUTH and credentials is None:
        return User(id="c7115117-26f8-432f-94db-4b896edf0654", email="dev@deallens.local", role="authenticated")

    try:
        token = credentials.credentials
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "HS256")

        if alg == "ES256":
            signing_key = _jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["ES256"],
                audience="authenticated",
            )
        else:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
            )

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
    supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY, options=_client_options)

    if settings.DEV_BYPASS_AUTH and credentials is None:
        # Use service role key for dev — bypasses RLS
        supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY, options=_client_options)
        return supabase

    token = credentials.credentials
    # Inject JWT to ensure RLS enforces access
    supabase.postgrest.auth(token)
    return supabase
