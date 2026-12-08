from core import config
from functions import *
from database import *
from dependencies import verify_api_key


logger = Logger(config)
router = APIRouter(
    prefix="/scraper",
    tags=["scraper"],
    responses={404: {"description": "Not found"}}
)

@router.post(
    "/create-project",
    response_model=Dict[str, str],
    summary="Create a new scraping project",
    description="Creates a new scraping project with specified name and keywords for authenticated user",
    responses={
        200: {"description": "Project successfully created"},
        400: {"description": "Project name already exists"},
        429: {"description": "Maximum project limit reached"},
        500: {"description": "Internal server error"}
    }
)
async def create_project(
    request: Request,
    project_name: str = Query(
        ...,
        title="Project Name",
        description="The name of the scraping project (will be normalized to use underscores instead of spaces)",
        min_length=1,
        max_length=50,
        regex="^[a-zA-Z0-9_ -]+$"
    ),
    keywords: str = Query(
        ...,
        title="Keywords",
        description="Comma-separated list of keywords for scraping (will be converted to lowercase)",
        min_length=1,
        max_length=200
    ),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency)
) -> Dict[str, str]:
    """
    Create a new scraping project.

    Args:
        request (Request): The incoming HTTP request object
        project_name (str): Name of the project to create
        keywords (str): Comma-separated list of keywords for scraping
        token (Dict[str, Union[str, int]]): Authentication token containing user information from verify_api_key dependency
        session (AsyncSession): Async database session

    Returns:
        Dict[str, str]: JSON response with success message

    Raises:
        HTTPException: If project name already exists (400) or user exceeds maximum project limit (429)
        JSONResponse: If an internal error occurs (500)
    """
    project_name = project_name.strip().replace(' ', '_')
    current_datetime = dt.datetime.utcnow()
    keywords = keywords.lower().split(',')

    params = {
        'route': '/scraper/create-project',
        'project_name': project_name,
        'token': token,
        'datetime': str(current_datetime)
    }

    try:
        # Count existing projects for the user
        result = await session.execute(
            select(ScrapingProject).filter(ScrapingProject.user_id == token['id'])
        )
        project_count = len(result.scalars().all())

        if project_count >= 3:
            raise HTTPException(
                status_code=429,
                detail="Maximum of 3 projects per user reached"
            )

        # Check if project name already exists for this user
        result = await session.execute(
            select(ScrapingProject).filter(
                ScrapingProject.user_id == token['id'],
                ScrapingProject.project_name == project_name
            )
        )
        existing_project = result.scalars().first()

        if existing_project:
            raise HTTPException(
                status_code=400,
                detail=f"Project name '{project_name}' already exists."
            )

        # Create new project
        new_project = ScrapingProject(
            id=generate_hashed_key(params),
            user_id=token['id'],
            datetime=current_datetime,
            project_name=project_name,
            meta_data={'keywords': keywords}
        )

        session.add(new_project)
        await session.commit()

        return {
            'response': 'successfully created project',
            'project': project_name,
            'datetime': str(current_datetime)
        }

    except HTTPException as he:
        raise he
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        return JSONResponse(status_code=500, content={"error": str(exc)})

@router.get(
    "/fetch-projects",
    summary="Fetch scraping projects",
    description="Fetch all scraping projects for the authenticated user or a specific project if project_name is provided.",
    responses={
        200: {"description": "Projects fetched successfully"},
        404: {"description": "Project not found"},
        500: {"description": "Internal server error"}
    }
)
async def fetch_projects(
    request: Request,
    project_name: str = Query(
        None,
        title="Project Name",
        description="The name of the scraping project to fetch",
        min_length=1,
        max_length=50,
        regex="^[a-zA-Z0-9_ -]+$"
    ),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency)
) -> dict:
    """
    Fetch user's scraping projects. If a project name is provided, return only that project.
    
    Args:
        request (Request): The incoming HTTP request object
        project_name (str, optional): Name of the project to fetch
        token (Dict[str, Union[str, int]]): Authentication token containing user information
        session (AsyncSession): Async database session
    
    Returns:
        Dict: JSON response containing project data or an error message
    """
    try:
        if project_name:
            # Fetch specific project
            result = await session.execute(
                select(ScrapingProject).filter(
                    ScrapingProject.user_id == token['id'],
                    ScrapingProject.project_name == project_name
                )
            )
            project = result.scalars().first()
            
            if not project:
                raise HTTPException(status_code=404, detail=f"Project '{project_name}' not found.")

            task_status = None
            if project.current_task_id:
                task = await get_task(project.current_task_id, session)
                task_status = task.status if task else None
            
            return {
                'response': 'success',
                'project': {
                    'id': project.id,
                    'project_name': project.project_name,
                    'datetime': str(project.datetime),
                    'meta_data': project.meta_data,
                    'current_task_id': project.current_task_id,
                    'status': task_status
                }
            }
        else:
            # Fetch all projects
            result = await session.execute(
                select(ScrapingProject).filter(
                    ScrapingProject.user_id == token['id']
                )
            )
            projects = result.scalars().all()
            
            project_list = []
            for project in projects:
                task_status = None
                if project.current_task_id:
                    task = await get_task(project.current_task_id, session)
                    task_status = task.status if task else None
                project_list.append({
                    'id': project.id,
                    'project_name': project.project_name,
                    'datetime': str(project.datetime),
                    'meta_data': project.meta_data,
                    'current_task_id': project.current_task_id,
                    'status': task_status
                })
            
            return {'response': 'success', 'projects': project_list}
    
    except HTTPException as he:
        raise he
    except Exception as exc:
        
        log_endpoint_error(logger, exc, request)
        return JSONResponse(status_code=500, content={"error": str(exc)})

@router.post(
    "/update-project",
    response_model=Dict[str, str],
    summary="Update an existing scraping project",
    description="Updates an existing scraping project with specified keywords for authenticated user",
    responses={
        200: {"description": "Project successfully updated"},
        500: {"description": "Internal server error"}
    }
)
async def update_project(
    request: Request,
    project_name: str = Query(
        ...,
        title="Project Name",
        description="The name of the scraping project (will be normalized to use underscores instead of spaces)",
        min_length=1,
        max_length=50,
        regex="^[a-zA-Z0-9_ -]+$"
    ),
    keywords: str = Query(
        ...,
        title="Keywords",
        description="Comma-separated list of keywords for scraping (will be converted to lowercase)",
        min_length=1,
        max_length=200
    ),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency)
) -> Dict[str, str]:
    """
    Update a scraping project.

    Args:
        request (Request): The incoming HTTP request object
        project_name (str): Name of the project to update. The exact project name.
        keywords (str): Comma-separated list of keywords for scraping
        token (Dict[str, Union[str, int]]): Authentication token containing user information from verify_api_key dependency
        session (AsyncSession): Async database session

    Returns:
        Dict[str, str]: JSON response with success message

    Raises:
        JSONResponse: If an internal error occurs (500)
    """
    keywords = keywords.lower().split(',')

    try:
        result = await session.execute(
            select(ScrapingProject).filter_by(project_name=project_name)
        )
        project = result.scalars().first()
        if not project:
            raise ValueError(f"Project '{project_name}' not found")
        
        project.meta_data = {'keywords': keywords}
        await session.commit()

        return {
            'response': 'successfully updated project',
            'project': project_name,
        }

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        return JSONResponse(status_code=500, content={"error": str(exc)})


@router.delete(
    "/delete-project",
    response_model=Dict[str, str],
    summary="Deletes an existing scraping project",
    description="Deletes an existing scraping project for authenticated user",
    responses={
        200: {"description": "Project successfully deleted"},
        500: {"description": "Internal server error"}
    }
)
async def delete_project(
    request: Request,
    project_name: str = Query(
        ...,
        title="Project Name",
        description="The name of the scraping project (will be normalized to use underscores instead of spaces)",
        min_length=1,
        max_length=50,
        regex="^[a-zA-Z0-9_ -]+$"
    ),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency)
) -> Dict[str, str]:
    """
    Delete a scraping project.

    Args:
        request (Request): The incoming HTTP request object
        project_name (str): Name of the project to delete. The exact project name.
        token (Dict[str, Union[str, int]]): Authentication token containing user information from verify_api_key dependency
        session (AsyncSession): Async database session

    Returns:
        Dict[str, str]: JSON response with success message

    Raises:
        JSONResponse: If an internal error occurs (500)
    """
    try:
        result = await session.execute(
            select(ScrapingProject).filter_by(project_name=project_name)
        )
        project = result.scalars().first()
        if not project:
            raise ValueError(f"Project '{project_name}' not found")
        
        await session.delete(project)
        await session.commit()

        return {
            'response': 'successfully deleted project',
            'project': project_name,
        }

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        return JSONResponse(status_code=500, content={"error": str(exc)})

@router.post(
    "/start-scraping-project",
    summary="Start a scraping project",
    description="Initiates a scraping task for a specified project, collecting images based on project keywords.",
    responses={
        200: {"description": "Scraping task started successfully"},
        400: {"description": "Invalid project or keywords"},
        404: {"description": "Project not found"},
        500: {"description": "Internal server error"}
    }
)
async def start_scraping_project(
    request: Request,
    background_tasks: BackgroundTasks,
    project_name: str = Query(
        ...,
        title="Project Name",
        description="The name of the scraping project (make sure it's the exact title including underscores)",
        min_length=1,
        max_length=50,
        regex="^[a-zA-Z0-9_ -]+$"
    ),
    resolution: str = Query(
        "original",
        title="Resolution",
        description="Desired image resolution (e.g., '1024x768', '800x600', or 'original' for no resizing)",
        regex="^(original|\d+x\d+)$"
    ),
    upload_key: str = Query(
        None,
        title="Upload Key",
        description="Optional upload key from storage service (currently unused).",
        min_length=32,
        max_length=250,
        regex="^https?://[a-zA-Z0-9\-._~:/?#@!$&'()*+,;=]+$"
    ),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency),
):
    """
    Start a scraping project by initiating a background task to collect images.

    Args:
        request (Request): The incoming HTTP request object
        background_tasks (BackgroundTasks): FastAPI background tasks
        project_name (str): Name of the project to start scraping
        resolution (str): Desired image resolution
        upload_key (str, optional): Storage service upload key (currently unused)
        token (Dict[str, Union[str, int]]): Authentication token
        session (AsyncSession): Async database session

    Returns:
        Dict: JSON response with task ID and status

    Raises:
        HTTPException: If project not found (404), keywords invalid (400), or internal error (500)
    """
    # Fetch project
    result = await session.execute(
        select(ScrapingProject).filter_by(project_name=project_name)
    )
    project = result.scalars().first()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    keywords = project.meta_data.get('keywords', [])
    
    if not keywords or not isinstance(keywords, list):
        raise HTTPException(status_code=400, detail="Keywords are missing or invalid")

    params = {'datetime': str(dt.datetime.utcnow()), 'keywords': keywords, 'resolution': resolution}
    task_id = generate_hashed_key(params)

    await set_task(task_id=task_id, user_id=token["id"], data=params, session=session)
    project.current_task_id = task_id
    await session.commit()

    async def scrape_images_task():
        try:
            keyword_results = {keyword: {"status": "pending", "image_count": 0, "errors": None} for keyword in keywords}
            image_urls_data_list = []
            failed_keywords = 0

            # Parse resolution (retained for potential future use)
            target_width, target_height = None, None
            if resolution != "original":
                try:
                    target_width, target_height = map(int, resolution.split('x'))
                    if target_width <= 0 or target_height <= 0:
                        raise ValueError("Invalid resolution dimensions")
                except ValueError:
                    await update_task(
                        task_id=task_id,
                        status="failed",
                        data={'message': 'Invalid resolution format'},
                        session=session
                    )
                    return

            async with httpx.AsyncClient() as client:
                for keyword in keywords:
                    task = await get_task(task_id, session)
                    if task.status == "stopped":
                        await update_task(
                            task_id, 
                            "stopped", 
                            {"message": "Task stopped by user", "keyword_results": keyword_results}, 
                            session
                        )
                        return
                    if task.status == "paused":
                        while task.status == "paused":
                            await asyncio.sleep(5)
                            task = await get_task(task_id, session)
                            if task.status == "stopped":
                                await update_task(
                                    task_id, 
                                    "stopped", 
                                    {"message": "Task stopped by user", "keyword_results": keyword_results}, 
                                    session
                                )
                                return

                    url_ = f'{config.API_BASE_URL}/pornpics/search?query={keyword}'
                    try:
                        response = await client.get(url_, headers=config.API_HEADERS)
                        if response.status_code == 200:
                            data = response.json()
                            posts = data.get("results", {}).get("posts", [])

                            if not posts:
                                keyword_results[keyword]["status"] = "no_results"
                                keyword_results[keyword]["errors"] = f"No images found for keyword '{keyword}'"
                                continue

                            image_urls_data_list.extend(
                                {'image_url': post['image_url'], 'title': post['title'], 'keyword': keyword}
                                for post in posts
                            )

                            gallery_urls = [post['gallery_url'] for post in posts]
                            total_galleries = min(3, len(gallery_urls)) if config.DEVELOPMENT else min(10, len(gallery_urls))

                            for gallery in gallery_urls[:total_galleries]:
                                formatted_url = gallery.split("https://www.pornpics.com")[-1]
                                gallery_url = f'{config.API_BASE_URL}/pornpics/gallery-image-links?gallery={formatted_url}'
                                gallery_response = await client.get(gallery_url, headers=config.API_HEADERS)

                                if gallery_response.status_code == 200:
                                    gallery_data = gallery_response.json()
                                    title = ' '.join(tag[-1] for tag in gallery_data['urls']['tags'])

                                    image_urls_data_list.extend(
                                        {'image_url': img_url, 'title': title, 'keyword': keyword}
                                        for img_url in gallery_data["urls"]["link_list"]
                                    )
                                else:
                                    keyword_results[keyword]["errors"] = (
                                        keyword_results[keyword]["errors"] or ""
                                    ) + f"Gallery fetch failed for {gallery}: {gallery_response.status_code}; "

                            keyword_results[keyword]["status"] = "success"
                            keyword_results[keyword]["image_count"] = sum(
                                1 for img in image_urls_data_list if img['keyword'] == keyword
                            )

                        else:
                            keyword_results[keyword]["status"] = "failed"
                            keyword_results[keyword]["errors"] = f"Search failed for '{keyword}': HTTP {response.status_code}"
                            failed_keywords += 1
                            continue

                    except Exception as exc:
                        keyword_results[keyword]["status"] = "failed"
                        keyword_results[keyword]["errors"] = f"Error scraping '{keyword}': {str(exc)}"
                        failed_keywords += 1
                        continue

                if not image_urls_data_list:
                    await update_task(
                        task_id=task_id,
                        status="failed",
                        data={
                            "message": "No images found for any keywords",
                            "keyword_results": keyword_results
                        },
                        session=session
                    )
                    project.current_task_id = None
                    await session.commit()
                    return

                # Update task with scraped data
                status = "completed" if failed_keywords < len(keywords) else "failed"
                await update_task(
                    task_id=task_id,
                    status=status,
                    data={
                        "image_data_list": image_urls_data_list,
                        "keyword_results": keyword_results,
                        "resolution": resolution
                    },
                    session=session
                )

                project.current_task_id = None
                await session.commit()

        except Exception as exc:
            await update_task(
                task_id=task_id,
                status="failed",
                data={
                    "message": f"Unexpected error: {str(exc)}",
                    "keyword_results": keyword_results
                },
                session=session
            )
            project.current_task_id = None
            await session.commit()
            logger.log(
                message=f"Scraping task failed: {str(exc)}", 
                severity="error", 
                meta_data={"task_id": task_id}
            )

    background_tasks.add_task(scrape_images_task)
    return {"task_id": task_id, "status": "started"}

@router.post("/pause-scraping-project")
async def pause_scraping_project(
    project_name: str = Query(...),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency),
):
    result = await session.execute(
        select(ScrapingProject).filter_by(project_name=project_name)
    )
    project = result.scalars().first()

    if not project or not project.current_task_id:
        raise HTTPException(status_code=404, detail="No active task found for this project")

    task = await get_task(project.current_task_id, session)
    if not task or task.status not in ["started", "in progress"]:
        raise HTTPException(status_code=400, detail="Task cannot be paused")

    await update_task(project.current_task_id, "paused", task.meta_data, session)
    return {"status": "paused", "task_id": project.current_task_id}

@router.post("/stop-scraping-project")
async def stop_scraping_project(
    project_name: str = Query(...),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency),
):
    result = await session.execute(
        select(ScrapingProject).filter_by(project_name=project_name)
    )
    project = result.scalars().first()

    if not project or not project.current_task_id:
        raise HTTPException(status_code=404, detail="No active task found for this project")

    task = await get_task(project.current_task_id, session)
    if not task or task.status not in ["started", "in progress", "paused"]:
        raise HTTPException(status_code=400, detail="Task cannot be stopped")

    await update_task(project.current_task_id, "stopped", {"message": "Task stopped by user"}, session)
    project.current_task_id = None
    await session.commit()
    return {"status": "stopped", "task_id": project.current_task_id}

@router.post("/resume-scraping-project")
async def resume_scraping_project(
    project_name: str = Query(...),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency),
):
    result = await session.execute(
        select(ScrapingProject).filter_by(project_name=project_name)
    )
    project = result.scalars().first()

    if not project or not project.current_task_id:
        raise HTTPException(status_code=404, detail="No active task found for this project")

    task = await get_task(project.current_task_id, session)
    if not task or task.status != "paused":
        raise HTTPException(status_code=400, detail="Task is not paused")

    await update_task(project.current_task_id, "in progress", task.meta_data, session)
    return {"status": "in progress", "task_id": project.current_task_id}

@router.get(
    "/analytics",
    summary="Fetch user scraping analytics",
    description="Retrieve analytics for a user's scraping tasks, including active scrapers, data collected, success rate, and graph data for trends and performance.",
    responses={
        200: {"description": "Analytics data successfully retrieved"},
        500: {"description": "Internal server error"}
    }
)
async def user_scraper_analytics(
    request: Request,
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency)
) -> Dict[str, Union[int, float, List[Dict]]]:
    """
    Fetch analytics for a user's scraping tasks.

    Args:
        request (Request): The incoming HTTP request object
        token (Dict[str, Union[str, int]]): Authentication token containing user information
        session (AsyncSession): Async database session

    Returns:
        Dict: Analytics data including active scrapers, data collected, success rate,
              and data for line graph (data collection trend) and bar graph (scraper performance)

    Raises:
        HTTPException: If an internal error occurs (500)
    """
    try:
        result = await session.execute(
            select(Task).filter(Task.user_id == token['id'])
        )
        tasks = result.scalars().all()

        if not tasks:
            return {
                "active_scrapers": 0,
                "data_collected": 0,
                "success_rate": 0.0,
                "data_collection_trend": [],
                "scraper_performance": []
            }

        active_scrapers = 0
        total_data_collected = 0
        successful_tasks = 0
        total_tasks = len(tasks)
        trend_data = {}
        performance_data = {}

        for task in tasks:
            if task.status in ["started", "in progress", "paused"]:
                active_scrapers += 1

            if task.status == "completed":
                successful_tasks += 1

            meta_data = task.meta_data or {}
            task_date = task.datetime.date().isoformat()
            if task_date not in trend_data:
                trend_data[task_date] = 0

            # Aggregate data for performance and total data collected
            keyword_results = meta_data.get("keyword_results", {})
            for keyword, result in keyword_results.items():
                image_count = result.get("image_count", 0)
                total_data_collected += image_count
                trend_data[task_date] += image_count

                if keyword not in performance_data:
                    performance_data[keyword] = {"success": 0, "total": 0}
                performance_data[keyword]["total"] += image_count
                if result.get("status") == "success":
                    performance_data[keyword]["success"] += image_count

        # Calculate success rate
        success_rate = (successful_tasks / total_tasks * 100) if total_tasks > 0 else 0.0

        # Format data for line graph (data collection trend)
        data_collection_trend = [
            {"date": date, "images_collected": count}
            for date, count in sorted(trend_data.items())
        ]

        # Format data for bar graph (scraper performance)
        scraper_performance = [
            {
                "keyword": keyword,
                "success_rate": (data["success"] / data["total"] * 100) if data["total"] > 0 else 0.0,
                "images_collected": data["total"]
            }
            for keyword, data in performance_data.items()
        ]

        return {
            "active_scrapers": active_scrapers,
            "data_collected": total_data_collected,
            "success_rate": round(success_rate, 2),
            "data_collection_trend": data_collection_trend,
            "scraper_performance": scraper_performance
        }

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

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

@router.post(
    "/create-zip-from-task/{task_id}",
    summary="Create ZIP file from task",
    description="Creates a ZIP file from the images associated with a specific task ID.",
    responses={
        200: {"description": "ZIP file created successfully"},
        403: {"description": "Unauthorized access to task"},
        404: {"description": "Task not found"},
        400: {"description": "Invalid task data"},
        500: {"description": "Internal server error"}
    }
)
async def create_zip_from_task(
    request: Request,
    task_id: str,
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
    session: AsyncSession = Depends(db_dependency)
) -> Dict[str, str]:
    """
    Create a ZIP file from images associated with a specific task ID.
    
    Args:
        request (Request): The incoming HTTP request object
        task_id (str): The ID of the task to create ZIP file from
        token (Dict[str, Union[str, int]]): Authentication token containing user information
        session (AsyncSession): Async database session
    
    Returns:
        Dict: JSON response with ZIP file details and download URL
    
    Raises:
        HTTPException: If task not found (404), unauthorized (403), invalid data (400), or internal error (500)
    """
    try:
        # Fetch task
        task = await get_task(task_id, session)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
            
        # Verify user ownership
        if task.user_id != str(token['id']):
            raise HTTPException(status_code=403, detail="Unauthorized access to task")
            
        # Get image data from task metadata
        image_urls_data_list = task.meta_data.get('image_data_list', [])
        if not image_urls_data_list:
            raise HTTPException(status_code=400, detail="No image data found for this task")
            
        # Extract keywords from keyword_results
        keyword_results = task.meta_data.get('keyword_results', {})
        if not keyword_results:
            raise HTTPException(status_code=400, detail="No keyword results found in task metadata")
            
        keywords = list(keyword_results.keys())
        if not keywords:
            raise HTTPException(status_code=400, detail="No keywords found in keyword results")
            
        # Use first keyword for naming, fallback to generic if none
        primary_keyword = keywords[0].replace(" ", "_") if keywords else "task"
        
        # Check if ZIP file already exists
        zip_filename = task.meta_data.get('zip_filename', f"{len(image_urls_data_list)}_{primary_keyword}_images_{task_id}.zip")
        zip_path = os.path.join(config.OUTPUT_DIR, zip_filename)
        if os.path.exists(zip_path) and task.meta_data.get('download_url'):
            logger.log(
                message=f"ZIP file already exists for task {task_id}",
                severity="info",
                meta_data={"task_id": task_id, "zip_filename": zip_filename}
            )
            return {
                'response': 'ZIP file already exists',
                'zip_filename': zip_filename,
                'download_url': task.meta_data['download_url']
            }
        
        # Create directory for temporary images
        keyword_dir = os.path.join(config.OUTPUT_DIR, f'{primary_keyword}-{task_id}')
        os.makedirs(keyword_dir, exist_ok=True)
        
        # Parse resolution from task metadata
        resolution = task.meta_data.get('resolution', 'original')
        target_width, target_height = None, None
        if resolution != "original":
            try:
                target_width, target_height = map(int, resolution.split('x'))
                if target_width <= 0 or target_height <= 0:
                    raise ValueError("Invalid resolution dimensions")
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid resolution format")
        
        # Download and process images
        async with httpx.AsyncClient(timeout=30.0) as client:
            with open(zip_path, 'wb') as zip_file:
                with ZipFile(zip_file, 'w') as zip_archive:
                    for image_data in image_urls_data_list:
                        try:
                            img_response = await client.get(image_data['image_url'])
                            if img_response.status_code == 200:
                                img_filename = generate_hashed_key(image_data) + ".jpg"
                                
                                # Process image resolution if specified
                                if target_width and target_height:
                                    img = Image.open(io.BytesIO(img_response.content))
                                    img = img.convert('RGB')
                                    img.thumbnail((target_width, target_height), Image.Resampling.LANCZOS)
                                    img_buffer = io.BytesIO()
                                    img.save(img_buffer, format="JPEG", quality=85)
                                    img_content = img_buffer.getvalue()
                                else:
                                    img_content = img_response.content
                                    
                                # Save image temporarily
                                img_path = os.path.join(keyword_dir, img_filename)
                                async with aiofiles.open(img_path, 'wb') as img_file:
                                    await img_file.write(img_content)
                                    
                                # Add to ZIP archive
                                zip_archive.write(img_path, arcname=img_filename)
                                
                            else:
                                logger.log(
                                    message=f"Failed to download image {image_data['image_url']}: HTTP {img_response.status_code}",
                                    severity="warning",
                                    meta_data={"task_id": task_id}
                                )
                        except Exception as exc:
                            logger.log(
                                message=f"Error processing image {image_data['image_url']}: {str(exc)}",
                                severity="error",
                                meta_data={"task_id": task_id}
                            )
                            continue
    
        try:
            shutil.rmtree(keyword_dir)
        except Exception as exc:
            logger.log(
                message=f"Failed to clean up temporary directory {keyword_dir}: {str(exc)}",
                severity="warning",
                meta_data={"task_id": task_id}
            )
        
        task.meta_data['zip_filename'] = zip_filename
        task.meta_data['download_url'] = f"/scraper/download-zip-file/{zip_filename}"
        flag_modified(task, "meta_data")
        await session.commit()
        
        logger.log(
            message=f"ZIP file created successfully for task {task_id}",
            severity="info",
            meta_data={"task_id": task_id, "zip_filename": zip_filename}
        )
        
        return {
            'response': 'ZIP file created successfully',
            'zip_filename': zip_filename,
            'download_url': f"/scraper/download-zip-file/{zip_filename}"
        }
    
    except HTTPException as he:
        raise he
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        return JSONResponse(status_code=500, content={"error": str(exc)})


@router.get("/download-zip-file/{filename}")
async def download_zip_file(request: Request, filename: str):
    try:
        file_path = os.path.join(config.OUTPUT_DIR, filename)
        if not os.path.exists(file_path):
            return JSONResponse(status_code=404, content={"status": "error", "message": "File not found"})

        return FileResponse(file_path, media_type='application/octet-stream', filename=filename)

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        return JSONResponse(status_code=500, content={"error": str(exc)})


