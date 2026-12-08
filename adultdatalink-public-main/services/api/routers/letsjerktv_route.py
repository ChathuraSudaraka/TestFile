from core import config
from functions import *
from dependencies import verify_api_key, application_logger

router = APIRouter(
    prefix="/letsjerktv",
    tags=["letsjerktv"],
    responses={404: {"description": "Not found"}}
)


def get_letsjerktv_api() -> LetsJerkApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return LetsJerkApi(proxies=proxy, headers=config.HEADERS)

@router.get("/feed")
async def get_letsjerktv_feed(
    request: Request,
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response."),
    lj_api: LetsJerkApi = Depends(get_letsjerktv_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)

) -> Union[dict, None]:
    try:
        response = lj_api.scrape_video_feed(
            page=page
        )
        return response
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/categories")
async def get_letsjerktv_categories(
    request: Request,
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response."),
    lj_api: LetsJerkApi = Depends(get_letsjerktv_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    try:
        response = lj_api.scrape_categories(
            page=page
        )
        return response
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))



@router.get("/category-videos")
async def get_letsjerktv_category_videos(
    request: Request,
    category: Union[str, None] = Query(None, description="Valid category (eg: 1080p)"),
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response."),
    lj_api: LetsJerkApi = Depends(get_letsjerktv_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    try:
        response = lj_api.scrape_category_videos(
            category=category,
            page=page
        )
        return response
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get(
    "/video-information",
    summary="Retrieve detailed information about a specific LetsJerk.tv video",
    description="""
    Fetches comprehensive metadata for a given LetsJerk.tv video URL. The endpoint scrapes details such as the video title, embed URL, download URL, thumbnail, tags, categories, and related videos. Results are cached to improve performance for repeated requests.
    
    **Note**: The provided URL must be a valid LetsJerk.tv video URL. Invalid URLs will result in a 400 error.
    """,
    responses={
        200: {
            "description": "Successful response with video information",
            "content": {
                "application/json": {
                    "example": {
                        "title": "[BrazzersExxtra] Luna Star (Libido Yoga)",
                        "embed_url": "https://mega.nz/embed/PlJFhQSY#__d2AzynmXkWSf0AJyAqtHymp1SGHYjEvT67QpM7rCk",
                        "download_url": "https://mega.nz/file/PlJFhQSY#__d2AzynmXkWSf0AJyAqtHymp1SGHYjEvT67QpM7rCk",
                        "thumbnail": "https://c.letsjerk.tv/wp-content/uploads/.../thumb.jpg",
                        "tags": ["1080p", "arousal", "brazzers", "yoga"],
                        "categories": ["1080p", "Pornstar"],
                        "related_videos": [
                            {
                                "title": "Related Video Title",
                                "video_link": "https://letsjerk.tv/related-video",
                                "thumbnail": "https://c.letsjerk.tv/wp-content/uploads/.../thumb.jpg",
                                "rating": "95%",
                                "quality": "1080p",
                                "duration": "10 min"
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
                    "example": {"detail": "Invalid LetsJerk.tv URL or failed to fetch data"}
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
async def get_letsjerktv_video_information(
    request: Request,
    video_url: Union[str, None] = Query(
        default='',
        description="The full LetsJerk.tv video URL to scrape information from. Example: https://letsjerk.tv/brazzersexxtra-luna-star-libido-yoga/",
        example="https://letsjerk.tv/brazzersexxtra-luna-star-libido-yoga/",
        min_length=1,
        regex=r"^https://letsjerk\.tv/.+$"
    ),
    lj_api: LetsJerkApi = Depends(get_letsjerktv_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Retrieve detailed metadata for a specific LetsJerk.tv video.

    Parameters:
    - **video_url**: A valid LetsJerk.tv video URL (e.g., https://letsjerk.tv/brazzersexxtra-luna-star-libido-yoga/).
    - **request**: FastAPI request object for logging purposes.

    Returns:
    - A dictionary containing video metadata including title, embed URL, download URL, thumbnail, tags, categories, and related videos.

    Raises:
    - **HTTPException (400)**: If the provided URL is invalid or scraping fails.
    - **HTTPException (500)**: If an unexpected server error occurs.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/letsjerk/video-information',
            'video_url': video_url
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        video_info = lj_api.scrape_video_info_from_url(video_url)
        set_cache(config.INFORMATION_CACHE, cache_key, video_info)
        return video_info

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")


@router.get("/pornstars")
async def get_letsjerktv_pornstars(
    request: Request,
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response."),
    lj_api: LetsJerkApi = Depends(get_letsjerktv_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    try:
        response = lj_api.scrape_pornstars(
            page=page
        )
        return response
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/pornstar-videos")
async def get_letsjerktv_pornstar_videos(
    request: Request,
    pornstar_url: Union[str, None] = Query(None, description="the url of the pornstar (eg: https://letsjerk.tv/performer/abella-danger/)"),
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response."),
    lj_api: LetsJerkApi = Depends(get_letsjerktv_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    try:
        response = lj_api.scrape_pornstar_videos(            
            pornstar_url=pornstar_url,
            page=page
        )
        return response
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/search")
async def search_letsjerktv_videos(
    request: Request,
    query: str = Query(None, description="Search query for videos."),
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 100000) but no more than total_pages received in response."),
    lj_api: LetsJerkApi = Depends(get_letsjerktv_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    try:
        response = lj_api.search_videos(
            query=query,
            page=page
        )
        return response
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))
