from fastapi import APIRouter, Request, HTTPException, Query, Depends
from core import config
from functions import *
from database import *
from dependencies import get_query_token

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import delete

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

@router.post("/delete-output-files/{token}", include_in_schema=False)
async def delete_output_files(request: Request,  token: str):
    await get_query_token(token)
    try:
        return clear_directory(config.OUTPUT_DIR)
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=500, detail=str(exc))


@router.delete("/tasks/clear", status_code=204, include_in_schema=False)
async def clear_tasks(request: Request, token: str, session: AsyncSession = Depends(db_dependency)):
    """
    Clears all tasks from the Task table.
    
    :param session: AsyncSession dependency
    """
    try:
        await session.execute(delete(Task))  # Deletes all rows in the Task table
        await session.commit()
    except SQLAlchemyError:
        await session.rollback()  # Rollback in case of error
        raise HTTPException(status_code=500, detail="Database error while clearing tasks")
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=500, detail=str(exc))