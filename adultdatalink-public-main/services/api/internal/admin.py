from typing import Union
from fastapi import APIRouter, Request, HTTPException, Query
from core import config
from functions import *
from dependencies import get_query_token

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    responses={404: {"description": "Not found"}}
)

logger = Logger(config)

@router.get("/fetch-logs", include_in_schema=False)
async def fetch_logs(token: str):
    await get_query_token(token)
    return {'log_type': 'service_log', 'logs': parse_log_file(config.SERVICE_LOG)}

@router.post("/clear-service-log-file", include_in_schema=False)
async def clear_service_log_file(request: Request, token: str):
    await get_query_token(token)
    try:
        clear_file(config.SERVICE_LOG)
        return {'success': 'successfully cleared service log'}
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=500, detail=str(exc))