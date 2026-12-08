from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/xvideos",
    tags=["xvideos"],
    responses={404: {"description": "Not found"}}
)

def get_xvideos_api() -> XvideosApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return XvideosApi(proxies=proxy, headers=config.HEADERS)


@router.get(
    "/feed",
    summary="Retrieve the Xvideos feed",
    description="""
    Fetches the latest video feed from Xvideos, optionally filtered by sexual orientation and paginated by page number.
    The endpoint returns a list of video metadata, including titles, thumbnails, durations, and links.

    **Parameters**:
    - **page**: Page number for pagination (1 to 100,000, limited by total_pages in response). Defaults to 0.
    - **sexual_orientation**: Filter by sexual orientation (e.g., 'shemale', 'gay'). Leave empty for straight content.

    **Returns**:
    - A list of video metadata objects containing details such as title, duration, thumbnail URL, and video URL.

    **Raises**:
    - **HTTPException (400)**: If invalid parameters are provided or fails.
    """,
    responses={
        200: {
            "description": "Successful response with video feed",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "title": "Sample Video Title",
                            "duration": "5 min",
                            "thumbnail_url": "https://cdn77-pic.xvideos-cdn.com/.../thumb.jpg",
                            "video_url": "https://www.xvideos.com/video.abc123/..."
                        }
                    ]
                }
            }
        },
        400: {
            "description": "Invalid parameters or error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to retrieve feed"}
                }
            }
        }
    }
)
async def get_xvideos_feed(
    request: Request,
    page: Union[int, None] = Query(0, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response"),
    sexual_orientation: Union[str, None] = Query('', description="Sexual orientation (e.g., shemale, gay). Leave empty for straight content"),
    xv_api: XvideosApi = Depends(get_xvideos_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/xvideos/feed',
            'page': page,
            'sexual_orientation': sexual_orientation
        })
        
        cached_feed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_feed:
            return cached_feed

        posts = xv_api.scrape_new(page, sexual_orientation)

        set_cache(config.INFORMATION_CACHE, cache_key, posts)
        return posts
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get(
    "/search",
    summary="Search for videos on Xvideos",
    description="""
    Searches Xvideos for videos based on a query string with optional filters for sorting, duration, quality, and date.
    Results are cached to improve performance for repeated requests. The endpoint returns a list of video metadata.

    **Parameters**:
    - **search_query**: The search term (e.g., 'Mia Khalifa'). Required.
    - **sort**: Sorting option. Valid values: 'relevance', 'uploaddate' (Newest), 'rating', 'length', 'views', 'random'. Defaults to None.
    - **durf**: Duration filter. Valid values: 'allduration', '1-3min' (Short videos), '3-10min' (Medium videos), '10-20min' (Long videos), '20min+' (Long videos). Defaults to None.
    - **quality**: Quality filter (e.g., 'all', 'hd', '1080P'). Defaults to None.
    - **datef**: Date filter (e.g., 'today', 'week', 'month'). Defaults to None.
    - **p**: Page filter (e.g., '1', '2', '20', '132'). Defaults to None.

    **Returns**:
    - A list of video metadata objects containing details such as title, duration, thumbnail URL, and video URL.

    **Raises**:
    - **HTTPException (422)**: If the search query is not specified.
    - **HTTPException (400)**: If invalid parameters are provided.
    """,
    responses={
        200: {
            "description": "Successful response with search results",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "title": "Search Result Video Title",
                            "duration": "7 min",
                            "thumbnail_url": "https://cdn77-pic.xvideos-cdn.com/.../thumb.jpg",
                            "video_url": "https://www.xvideos.com/video.def456/..."
                        }
                    ]
                }
            }
        },
        422: {
            "description": "Search query not specified",
            "content": {
                "application/json": {
                    "example": {"detail": "Search query not specified"}
                }
            }
        },
        400: {
            "description": "Invalid parameters or error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to retrieve search results"}
                }
            }
        }
    }
)
async def get_xvideos_search(
    request: Request, 
    search_query: Union[str, None] = Query('', description="Search query (e.g., Mia Khalifa). Required"),
    sort: Union[str, None] = Query(None, description="Sorting option. Valid values: relevance, uploaddate (Newest), rating, length, views, random"),
    durf: Union[str, None] = Query(None, description="Duration filter. Valid values: allduration, 1-3min (Short videos), 3-10min (Medium videos), 10-20min (Long videos), 20min+ (Long videos)"),
    quality: Union[str, None] = Query(None, description="Quality filter (e.g., all, hd, 1080P)"),
    datef: Union[str, None] = Query(None, description="Date filter (e.g., today, week, month)"),
    p: Union[int, None] = Query(None, description="Page filter (e.g., 1, 2, 20, 132)"),
    xv_api: XvideosApi = Depends(get_xvideos_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        if not search_query:
            raise HTTPException(status_code=422, detail='Search query not specified')

        params = {
            'route': '/xvideos/search',
            'search_query': search_query,
            'sort': sort,
            'durf': durf,
            'quality': quality,
            'datef': datef,
            'p':p
        }
        
        # Clean up parameters by removing None values
        params = {k: v for k, v in params.items() if v is not None}

        # Generate cache key based on cleaned-up parameters
        cache_key = generate_cache_key(params)
        
        cached_posts = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_posts:
            return cached_posts

        
        posts = xv_api.scrape_search(search_query, params)

        set_cache(config.INFORMATION_CACHE, cache_key, posts)
        return posts
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get(
    "/pornstar",
    summary="Retrieve pornstar information from Xvideos",
    description="""
    Fetches detailed information about a pornstar from Xvideos using the provided model name. 
    The endpoint returns metadata such as total video views, profile hits, last activity, and tags.

    **Parameters**:
    - **model_name**: The name of the pornstar (e.g., 'Abella Danger'). Required, must not be empty or whitespace-only.

    **Returns**:
    - A dictionary containing the pornstar's metadata, such as total video views, profile hits, and tags.

    **Raises**:
    - **HTTPException (400)**: If the model name is empty, whitespace-only.
    """,
    responses={
        200: {
            "description": "Successful response with pornstar information",
            "content": {
                "application/json": {
                    "example": {
                        "total_video_views": "150M",
                        "profile_hits": "2.3M",
                        "last_activity": "2025-04-05",
                        "tags": ["brunette", "anal"]
                    }
                }
            }
        },
        400: {
            "description": "Invalid model name or error",
            "content": {
                "application/json": {
                    "example": {"detail": "Pornstar model_name cannot be empty or whitespace-only"}
                }
            }
        }
    }
)
async def get_xvideos_pornstar_information(
    request: Request,
    model_name: Union[str, None] = Query('', description="The name of the pornstar to retrieve information for. Required, must not be empty or whitespace-only"),
    xv_api: XvideosApi = Depends(get_xvideos_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    if not model_name or model_name.strip() == '':
        raise HTTPException(status_code=400, detail="Pornstar model_name cannot be empty or whitespace-only")

    try:
        cache_key = generate_cache_key({
            'route': '/xvideos/pornstar',
            'model_name': model_name.strip()
        })

        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        info = xv_api.scrape_star_info(model_name.strip())
        set_cache(config.INFORMATION_CACHE, cache_key, info)
        return info

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Failed to retrieve pornstar information: {str(exc)}")

@router.get(
    "/categories",
    summary="Retrieve Xvideos categories",
    description="""
    Fetches a list of video categories from Xvideos, optionally filtered by sexual orientation. 
    The endpoint returns a list of category metadata, including category names and links.

    **Parameters**:
    - **sexual_orientation**: Filter by sexual orientation (e.g., 'shemale', 'gay'). Leave empty for straight content.

    **Returns**:
    - A list of category metadata objects containing details such as category name and URL.

    **Raises**:
    - **HTTPException (400)**
    """,
    responses={
        200: {
            "description": "Successful response with categories",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "name": "Amateur",
                            "url": "https://www.xvideos.com/c/Amateur"
                        }
                    ]
                }
            }
        },
        400: {
            "description": "error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to retrieve categories"}
                }
            }
        }
    }
)
async def get_xvideos_categories(
    request: Request,
    sexual_orientation: Union[str, None] = Query('', description="Sexual orientation (e.g., shemale, gay). Leave empty for straight content"),
    xv_api: XvideosApi = Depends(get_xvideos_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/xvideos/categories',
            'sexual_orientation': sexual_orientation
        })

        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        info = xv_api.scrape_categories(sexual_orientation)

        set_cache(config.INFORMATION_CACHE, cache_key, info)
        return info
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get(
    "/pornstars-index",
    summary="Retrieve a paginated index of pornstars from Xvideos",
    description="""
    Fetches a paginated list of pornstars from Xvideos. The endpoint returns a list of pornstar metadata, 
    including names and profile URLs.

    **Parameters**:
    - **page**: Page number for pagination (1 to 100,000, limited by total_pages in response). Defaults to 0.

    **Returns**:
    - A list of pornstar metadata objects containing details such as name and profile URL.

    **Raises**:
    - **HTTPException (400)**
    """,
    responses={
        200: {
            "description": "Successful response with pornstars index",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "name": "Abella Danger",
                            "profile_url": "https://www.xvideos.com/pornstar/abella-danger"
                        }
                    ]
                }
            }
        },
        400: {
            "description": "error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to retrieve pornstars index"}
                }
            }
        }
    }
)
async def get_pornstars_index(
    request: Request,
    page: Union[int, None] = Query(0, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response"),
    xv_api: XvideosApi = Depends(get_xvideos_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/xvideos/pornstars-index',
            'page': page
        })

        cached_pornstars = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_pornstars:
            return cached_pornstars

        pornstars = xv_api.scrape_pornstars_index(page)

        set_cache(config.INFORMATION_CACHE, cache_key, pornstars)
        return pornstars
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get(
    "/video-information",
    summary="Retrieve detailed information about a specific Xvideos video",
    description="""
    Fetches comprehensive metadata for a given Xvideos video URL. The endpoint scrapes details such as the video title, duration, quality, uploader information, model details, tags, like/dislike counts, video URLs (HD and SD), embed URL, and related videos. Results are cached to improve performance for repeated requests.
    
    **Note**: The provided URL must be a valid Xvideos video URL. Invalid URLs will result in a 400 error.
    """,
    responses={
        200: {
            "description": "Successful response with video information",
            "content": {
                "application/json": {
                    "example": {
                        "title": "FLESHLIGHT HANDJOB with Adorable Blonde Emma Sirus",
                        "duration": "9 min",
                        "quality": "1080p",
                        "uploader": {
                            "name": "Edge Queens",
                            "url": "https://www.xvideos.com/edge-queens",
                            "subscribers": "34k"
                        },
                        "model": {
                            "name": "Emma Sirus",
                            "subscribers": "25k"
                        },
                        "metadata": {
                            "views": "3,266,090"
                        },
                        "tags": ["cumshot", "teen", "handjob", "teasing"],
                        "like_count": "4k",
                        "dislike_count": "2.1k",
                        "like_percentage": "96.1%",
                        "dislike_percentage": "3.9%",
                        "hd_url": "https://cdn77-vid-mp4.xvideos-cdn.com/.../video.mp4",
                        "sd_url": "https://cdn77-vid-mp4.xvideos-cdn.com/.../video.mp4",
                        "embed_url": "<iframe src='https://www.xvideos.com/embedframe/kbduiedd299'...>",
                        "related_videos": [
                            {
                                "title": "Related Video Title",
                                "views": "1,234,567",
                                "duration": "8 min",
                                "thumbnail_url": "https://cdn77-pic.xvideos-cdn.com/.../thumb.jpg"
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid video URL or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid Xvideos URL or failed to fetch data"}
                }
            }
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {"detail": "Internal server error occurred"}
                }
            }
        }
    },
    tags=["Video Information"]
)
async def get_video_information(
    request: Request,
    video_url: Union[str, None] = Query(
        default='',
        description="The full Xvideos video URL to scrape information from. Example: https://www.xvideos.com/video.ohdpivf9421/perv_stepsister_takes_massive_dick_in_anal_-_pervteen",
        example="https://www.xvideos.com/video.kbduiedd299/fleshlight_handjob_with_adorable_blonde_emma_sirus",
        min_length=1,
        regex=r"^https://www\.xvideos\.com/video\.[a-zA-Z0-9]+/.+$"
    ),
    xv_api: XvideosApi = Depends(get_xvideos_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Retrieve detailed metadata for a specific Xvideos video.

    Parameters:
    - **video_url**: A valid Xvideos video URL (e.g., https://www.xvideos.com/video.ohdpivf9421/...).
    - **request**: FastAPI request object for logging purposes.

    Returns:
    - A dictionary containing video metadata including title, duration, quality, uploader details, model details, tags, like/dislike counts, video URLs, embed URL, and related videos.

    Raises:
    - **HTTPException (400)**: If the provided URL is invalid or scraping fails.
    - **HTTPException (500)**: If an unexpected server error occurs.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/xvideos/video-information',
            'video_url': video_url
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        video_info = xv_api.scrape_video_information(video_url)
        set_cache(config.INFORMATION_CACHE, cache_key, video_info)
        return video_info

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

