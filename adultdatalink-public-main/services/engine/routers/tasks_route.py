from core import config
from functions import *
from database import *
from dependencies import verify_api_key

logger = Logger(config)
router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    responses={404: {"description": "Not found"}}
)

@router.get("/task-status/{task_id}")
async def get_task_status(task_id: str, session: AsyncSession = Depends(db_dependency)):
    task_info = await get_task(task_id=task_id, session=session)

    if not task_info:
        raise HTTPException(status_code=404, detail="Task not found")

    task_dict = task_info.__dict__.copy()
    del task_dict['_sa_instance_state']
    task_dict['datetime'] = str(task_dict.get('datetime', ''))

    if task_info.status == "completed":
        return JSONResponse(content=task_dict)
    elif task_info.status == "failed":
        return JSONResponse(
            status_code=500, 
            content={"status": task_info.status, "message": task_info.meta_data.get("message", "Unknown error")}
        )
    else:
        return {"status": task_info.status, "started": task_dict['datetime'], "task_info": task_info.meta_data}

@router.get(
    "/fetch-tasks",
    summary="Fetch all user tasks",
    description="Retrieve all tasks for the authenticated user, including their status and metadata.",
    responses={
        200: {"description": "Tasks fetched successfully"},
        404: {"description": "No tasks found"},
        500: {"description": "Internal server error"}
    }
)
async def fetch_tasks(
    request: Request,
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency)
) -> Dict[str, Any]:
    """
    Fetch all tasks for the authenticated user.
    
    Args:
        request (Request): The incoming HTTP request object
        token (Dict[str, Union[str, int]]): Authentication token containing user information
        session (AsyncSession): Async database session
    
    Returns:
        Dict: JSON response containing list of tasks with their details
    
    Raises:
        HTTPException: If no tasks are found (404) or internal error occurs (500)
    """
    try:
        result = await session.execute(
            select(Task).filter(Task.user_id == token['id'])
        )
        tasks = result.scalars().all()
        
        if not tasks:
            raise HTTPException(status_code=404, detail="No tasks found for this user")

        task_list = []
        for task in tasks:
            task_dict = {
                'id': task.id,
                'status': task.status,
                'datetime': str(task.datetime),
                'meta_data': task.meta_data,
                'user_id': task.user_id
            }
            task_list.append(task_dict)
            
        return {
            'response': 'success',
            'tasks': task_list
        }
    
    except HTTPException as he:
        raise he
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        return JSONResponse(status_code=500, content={"error": str(exc)})