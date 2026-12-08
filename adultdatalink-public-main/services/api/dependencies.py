from core import config
from functions import *
import secrets

security = HTTPBearer(auto_error=False, scheme_name="API Key")  # auto_error=False is key!
query_api_key = APIKeyQuery(name="api_key", auto_error=False)   # <-- NEW: accepts ?api_key=
header_api_key = APIKeyHeader(name="X-API-Key", auto_error=False)

app_logger = Logger(config)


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
    Accepts API key from:
      • Authorization: Bearer <api_key>
      • ?api_key=<api_key> (query parameter)
      • X-API-Key: <api_key> (header)
    Validates against the API_KEYS environment variable.
    When API_KEYS is empty the API is open and no key is required.
    """
    if not config.API_KEYS:
        return {}

    token = (credentials.credentials if credentials and credentials.credentials else None) or query_key or header_key
    if not token or not any(secrets.compare_digest(token, key) for key in config.API_KEYS):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API Key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {}

def application_logger() -> Logger:
    return app_logger
