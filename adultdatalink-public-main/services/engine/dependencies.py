from fastapi import HTTPException, Security, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader, APIKeyQuery
from core import config
from functions import *
import hashlib
import secrets

security = HTTPBearer(auto_error=False, scheme_name="API Key")
query_api_key = APIKeyQuery(name="api_key", auto_error=False)
header_api_key = APIKeyHeader(name="X-API-Key", auto_error=False)


async def get_query_token(token: str):
    if not config.ADMIN_TOKEN or not secrets.compare_digest(token, config.ADMIN_TOKEN):
        raise HTTPException(status_code=403, detail="Invalid query token provided")

async def verify_api_key(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security),
    query_key: Optional[str] = Security(query_api_key),
    header_key: Optional[str] = Security(header_api_key)
) -> dict:
    """
    Validates the caller against the API_KEYS environment variable.
    Returns {"id": <owner id>} used to scope scraping projects and tasks:
    a stable hash of the key, or "local" when API_KEYS is empty (open mode).
    """
    if not config.API_KEYS:
        user_id = "local"
    else:
        token = (credentials.credentials if credentials and credentials.credentials else None) or query_key or header_key
        if not token or not any(secrets.compare_digest(token, key) for key in config.API_KEYS):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing API Key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        user_id = "key-" + hashlib.sha256(token.encode()).hexdigest()[:16]

    request.state.user_id = user_id
    return {"id": user_id}
