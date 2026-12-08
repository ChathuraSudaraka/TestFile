from core import config
from functions import *
from dependencies import verify_api_key, application_logger



router = APIRouter(
    prefix="/xnxx",
    tags=["xnxx"],
    responses={404: {"description": "Not found"}}
)


def get_xnxx_api() -> XnxxApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return XnxxApi(proxies=proxy, headers=config.HEADERS)


@router.get("/pornstar-videos", include_in_schema=False)
async def fetch_pornstar_videos_route(
    request: Request,
    name: str,
    page_number: Union[int, None] = Query(None, description="Page number for paginated results (optional)"),
    xnxx_api: XnxxApi = Depends(get_xnxx_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    """
    Fetch videos selection for a given pornstar.
    
    Params:
        name: Pornstar name (required).
        page_number: Page number for paginated results (optional).
    """
    try:
        # Call the fetch_pornstar_videos function
        pornstar_videos_data = xnxx_api.fetch_pornstar_videos(name=name, page_number=page_number)

        if 'error' in pornstar_videos_data:
            raise HTTPException(status_code=404, detail=pornstar_videos_data['error'])

        return pornstar_videos_data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="An error occurred while fetching pornstar videos.")


@router.get("/todays-selection")
async def fetch_todays_selection_route(
    request: Request,
    date: str,
    page_number: Union[int, None] = Query(None, description="Page number for paginated results (optional)"),
    xnxx_api: XnxxApi = Depends(get_xnxx_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    """
    Fetch today's selection for a given date (YYYY-MM-DD).
    
    Params:
        date: Date in YYYY-MM-DD format (required).
        page_number: Page number for paginated results (optional).
    """
    try:
        # Validate date format (YYYY-MM-DD)
        if not re.match(r"\d{4}-\d{2}-\d{2}", date):
            raise HTTPException(status_code=422, detail="Invalid date format. Use YYYY-MM-DD format.")

        # Call the fetch_todays_selection function
        todays_selection_data = xnxx_api.fetch_todays_selection(date=date, page_number=page_number)

        if 'error' in todays_selection_data:
            raise HTTPException(status_code=404, detail=todays_selection_data['error'])

        return todays_selection_data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="An error occurred while fetching today's selection.")


@router.get("/best-videos")
async def fetch_best_videos_route(
    request: Request,
    date: str,
    page_number: Union[int, None] = Query(None, description="Page number for paginated results (optional)"),
    xnxx_api: XnxxApi = Depends(get_xnxx_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    """
    Fetch the best videos for a given date (YYYY-MM format).
    
    Params:
        date: Date in YYYY-MM format (required).
        page_number: Page number for paginated results (optional).
    """
    try:
        # Validate date format (YYYY-MM)
        if not re.match(r"\d{4}-\d{2}", date):
            raise HTTPException(status_code=422, detail="Invalid date format. Use YYYY-MM format.")

        # Call the fetch_best_videos function
        best_videos_data = xnxx_api.fetch_best_videos(date=date, page_number=page_number)

        if 'error' in best_videos_data:
            raise HTTPException(status_code=404, detail=best_videos_data['error'])

        return best_videos_data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="An error occurred while fetching best videos.")


@router.get("/hits")
async def fetch_hits_route(
    request: Request,
    period: str = Query("", description="Time period (all, day, week, month)"),
    page_number: Union[int, None] = Query(None, description="Page number for paginated results (optional)"),
    xnxx_api: XnxxApi = Depends(get_xnxx_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    """
    Fetch hits for a given period (day, week, month, or all). 
    
    Params:
        period: Time period (day, week, month). Leave Blank for all
        page_number: Page number for paginated results (optional).
    """
    try:
        if period not in {"", "day", "week", "month"}:
            raise HTTPException(status_code=422, detail=f'Invalid period: {period}. Valid options: all, day, week, month.')

        hits_data = xnxx_api.fetch_hits(period=period, page_number=page_number)

        if 'error' in hits_data:
            raise HTTPException(status_code=404, detail=hits_data['error'])

        return hits_data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="An error occurred while fetching hits.")

@router.get("/search")
async def search_route(
    request: Request,
    query: Union[str, None] = None,
    mode: str = "default",
    period: str = "ever",
    length: str = "all",
    quality: str = "all",
    page_number: Union[int, None] = None,
    xnxx_api: XnxxApi = Depends(get_xnxx_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    """
    Search xnxx for galleries based on a query and optional parameters.
    
    Params:
        query: A string representing the search query (required).
        mode: Search mode (default, hits, random).
        period: Time period (ever, year, month).
        length: Video length filter (all, 0-10min, 10min+, 10-20min, 20min+).
        quality: Video quality filter (all, hd-only, fullhd).
        page_number: Page number for paginated results (optional).
    """
    try:
        query = query.strip() if query else ''
        if not query:
            raise HTTPException(status_code=422, detail='Query parameter is required and cannot be empty')

        # Call the updated search_xnxx function
        search_results = xnxx_api.search(
            query=query,
            mode=mode,
            period=period,
            length=length,
            quality=quality,
            page_number=page_number
        )

        if not search_results or 'error' in search_results:
            raise HTTPException(status_code=404, detail=f'No results found for query: {query}')

        return {'results': search_results}

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f'{exc}')

@router.get("/tags", include_in_schema=True)
async def fetch_tags_route(
    request: Request,
    filter_by: str = Query("all", description="Filter tags by letter or alphanumeric value. Defaults to 'all'."),
    xnxx_api: XnxxApi = Depends(get_xnxx_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    """
    Fetch tags based on the provided filter.
    
    Params:
        filter_by: The letter or word 'alphanumeric' value to filter tags by. Default is 'all'
    """
    try:
        # Call the get_tags function with the provided filter
        tags_data = xnxx_api.get_tags(filter_by=filter_by)

        if 'error' in tags_data:
            raise HTTPException(status_code=404, detail=tags_data['error'])

        return tags_data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="An error occurred while fetching tags.")


@router.get(
    "/video-information",
    summary="Retrieve detailed information about a specific XNXX video",
    description="""
    Fetches comprehensive metadata for a given XNXX video URL. The endpoint scrapes details such as the video title, duration, quality, view count, rating, likes, dislikes, tags, embed URL, comments, description, and video URLs (high and low quality). Results are cached to improve performance for repeated requests.
    
    **Note**: The provided URL must be a valid XNXX video URL. Invalid URLs will result in a 400 error.
    """,
    responses={
        200: {
            "description": "Successful response with video information",
            "content": {
                "application/json": {
                    "example": {
                        "title": "Cum Gluttons: Try Not To Cum Challenge - Emma Hix, Nathan Bronson, Vanna Bardot, Rocky Emerson",
                        "duration": "6min",
                        "quality": "720p",
                        "view_count": "243000",
                        "rating": "99.01%",
                        "likes": "142",
                        "dislikes": "34",
                        "tags": ["premature", "try not to cum challenge", "emma hix", "vanna bardot", "rocky emerson"],
                        "embed_url": "<iframe src='https://www.xnxx.com/embedframe/ucedibh2c91' frameborder=0 width=510 height=400 scrolling=no allowfullscreen=allowfullscreen></iframe>",
                        "description": "Nathan Bronson returns home and finds his girlfriend Rocky Emerson waiting in the bedroom with two of her friends, Emma Hix and Vanna Bardot...",
                        "comments": [
                            {
                                "user": "Omg",
                                "date": "May 31, 2024, 9:54 PM",
                                "message": "Luck me all Permission.",
                                "votes_up": "1",
                                "votes_down": "1"
                            }
                        ],
                        "video_url": "https://www.xnxx.com/video-1c0w4x94/cum_gluttons_try_not_to_cum_challenge_-_emma_hix_nathan_bronson_vanna_bardot_rocky_emerson",
                        "high_url": "https://cdn77-vid-mp4.xnxx-cdn.com/.../xvideos.com_21fa6c2a062e127a18aa81a65fcbdc4d.mp4",
                        "low_url": "https://cdn77-vid-mp4.xnxx-cdn.com/.../xvideos.com_21fa6c2a062e127a18aa81a65fcbdc4d.mp4",
                        "thumbnail_url": "https://cdn77-pic.xnxx-cdn.com/videos/thumbs169xnxxposter/21/fa/6c/21fa6c2a062e127a18aa81a65fcbdc4d/21fa6c2a062e127a18aa81a65fcbdc4d.8.jpg"
                    }
                }
            }
        },
        400: {
            "description": "Invalid video URL or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid XNXX URL or failed to fetch data"}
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
        description="The full XNXX video URL to scrape information from. Example: https://www.xnxx.com/video-1c0w4x94/cum_gluttons_try_not_to_cum_challenge_-_emma_hix_nathan_bronson_vanna_bardot_rocky_emerson",
        example="https://www.xnxx.com/video-1c0w4x94/cum_gluttons_try_not_to_cum_challenge_-_emma_hix_nathan_bronson_vanna_bardot_rocky_emerson",
        min_length=1,
        regex=r"^https://www\.xnxx\.com/video-[a-zA-Z0-9]+/.+$"
    ),
    xnxx_api: XnxxApi = Depends(get_xnxx_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Retrieve detailed metadata for a specific XNXX video.

    Parameters:
    - **video_url**: A valid XNXX video URL (e.g., https://www.xnxx.com/video-1c0w4x94/...).
    - **request**: FastAPI request object for logging purposes.

    Returns:
    - A dictionary containing video metadata including title, duration, quality, view count, rating, likes, dislikes, tags, embed URL, comments, description, and video URLs.

    Raises:
    - **HTTPException (400)**: If the provided URL is invalid or scraping fails.
    - **HTTPException (500)**: If an unexpected server error occurs.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/xnxx/video-information',
            'video_url': video_url
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        video_info = xnxx_api.scrape_video_information(video_url)
        if 'error' in video_info:
            raise HTTPException(status_code=400, detail=video_info['error'])

        set_cache(config.INFORMATION_CACHE, cache_key, video_info)
        return video_info

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")