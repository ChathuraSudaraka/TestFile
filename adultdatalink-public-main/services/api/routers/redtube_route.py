from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/redtube",
    tags=["redtube"],
    responses={404: {"description": "Not found"}}
)

def get_redtube_api() -> RedtubeApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return RedtubeApi(proxies=proxy, headers=config.HEADERS)


@router.get(
    "/search",
    response_model=Dict,
    summary="Search for videos",
    description=(
        "Retrieves a list of videos from the RedTube API based on a search query and optional filters. "
        "Supports filtering by category, tags, stars, thumbnail size, sort order, and period. "
        "Results are paginated and cached to optimize performance for repeated queries."
    ),
    responses={
        200: {
            "description": "Successful response with a list of videos",
            "content": {
                "application/json": {
                    "example": {
                        "count": 100,
                        "videos": [
                            {
                                "video_id": "12345",
                                "title": "Example Video",
                                "url": "https://www.redtube.com/12345",
                                "duration": "10:30",
                                "rating": 85,
                                "views": 100000,
                                "thumb": "https://img.redtube.com/thumbs/12345.jpg"
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid query parameters",
            "content": {
                "application/json": {
                    "example": {"api_error": "Invalid thumbsize value", "code": 400}
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_search(
    request: Request,
    search: Union[str, None] = Query(None, description="Search query string, e.g., 'teens' or 'anal'."),
    category: Union[str, None] = Query(None, description="Filter by category, e.g., 'amateur'."),
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 1000000)."),
    tags: Union[List[str], None] = Query(None, description="List of tags to filter by, e.g., ['Teen', 'Amateur']."),
    stars: Union[List[str], None] = Query(None, description="List of star names to filter by, e.g., ['Abella Danger']."),
    thumbsize: Union[str, None] = Query(None, description="Thumbnail size. Valid values: 'small', 'medium', 'big', 'all', 'medium1', 'medium2'."),
    ordering: Union[str, None] = Query(None, description="Sort order. Valid values: 'newest', 'mostviewed', 'rating'."),
    period: Union[str, None] = Query(None, description="Period for ordering. Valid values: 'weekly', 'monthly', 'alltime'. Requires 'ordering'."),
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/search',
            'search': search,
            'category': category,
            'page': page,
            'tags': tags,
            'stars': stars,
            'thumbsize': thumbsize,
            'ordering': ordering,
            'period': period
        })

        cached_search = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_search:
            return cached_search

        response = redtube_api.searchVideos(
            category=category,
            page=page,
            search=search,
            tags=tags,
            stars=stars,
            thumbsize=thumbsize,
            ordering=ordering,
            period=period
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/video",
    response_model=Dict,
    summary="Retrieve video details by ID",
    description=(
        "Fetches detailed information for a specific video using its ID. "
        "Optionally specifies thumbnail size. Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with video details",
            "content": {
                "application/json": {
                    "example": {
                        "video": {
                            "video_id": "12345",
                            "title": "Example Video",
                            "url": "https://www.redtube.com/12345",
                            "duration": "10:30",
                            "rating": 85,
                            "views": 100000,
                            "thumb": "https://img.redtube.com/thumbs/12345.jpg"
                        }
                    }
                }
            }
        },
        400: {
            "description": "Invalid video ID",
            "content": {
                "application/json": {
                    "example": {"api_error": "Missing video_id", "code": 400}
                }
            }
        },
        404: {
            "description": "Video not found",
            "content": {
                "application/json": {
                    "example": {"api_error": "Video not found", "code": 404}
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_video_by_id(
    request: Request,
    video_id: str = Query(..., description="The video ID to retrieve details for, e.g., '12345'."),
    thumbsize: Union[str, None] = Query(None, description="Thumbnail size. Valid values: 'small', 'medium', 'big', 'all', 'medium1', 'medium2'."),
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/video',
            'video_id': video_id,
            'thumbsize': thumbsize
        })

        cached_video = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_video:
            return cached_video

        response = redtube_api.getVideoById(
            video_id=video_id.strip(),
            thumbsize=thumbsize
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/is-video-active",
    response_model=Dict,
    summary="Check if a video is active",
    description=(
        "Checks whether a specific video is active (available) on RedTube using its ID. "
        "Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with video status",
            "content": {
                "application/json": {
                    "example": {
                        "video_id": "12345",
                        "active": True
                    }
                }
            }
        },
        400: {
            "description": "Invalid video ID",
            "content": {
                "application/json": {
                    "example": {"api_error": "Missing video_id", "code": 400}
                }
            }
        },
        404: {
            "description": "Video not found",
            "content": {
                "application/json": {
                    "example": {"api_error": "Video not found", "code": 404}
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_is_video_active(
    request: Request,
    video_id: str = Query(..., description="The video ID to check if active, e.g., '12345'."),
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/is-video-active',
            'video_id': video_id
        })

        cached_status = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_status:
            return cached_status

        response = redtube_api.isVideoActive(
            video_id=video_id.strip()
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/video-embed-code",
    response_model=Dict,
    summary="Retrieve video embed code",
    description=(
        "Fetches the embed code for a specific video using its ID. "
        "Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with video embed code",
            "content": {
                "application/json": {
                    "example": {
                        "video_id": "12345",
                        "embed_code": "<iframe src='https://www.redtube.com/embed/12345' ...></iframe>"
                    }
                }
            }
        },
        400: {
            "description": "Invalid video ID",
            "content": {
                "application/json": {
                    "example": {"api_error": "Missing video_id", "code": 400}
                }
            }
        },
        404: {
            "description": "Video not found",
            "content": {
                "application/json": {
                    "example": {"api_error": "Video not found", "code": 404}
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_video_embed_code(
    request: Request,
    video_id: str = Query(..., description="The video ID to retrieve embed code for, e.g., '12345'."),
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/video-embed-code',
            'video_id': video_id
        })

        cached_embed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_embed:
            return cached_embed

        response = redtube_api.getVideoEmbedCode(
            video_id=video_id.strip()
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/deleted-videos",
    response_model=Dict,
    summary="Retrieve list of deleted videos",
    description=(
        "Fetches a paginated list of videos that have been deleted from RedTube. "
        "Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with list of deleted videos",
            "content": {
                "application/json": {
                    "example": {
                        "count": 50,
                        "videos": [
                            {"video_id": "12345", "title": "Deleted Video", "deleted_at": "2025-08-01"}
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid page number",
            "content": {
                "application/json": {
                    "example": {"api_error": "Invalid page number", "code": 400}
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_deleted_videos(
    request: Request,
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 1000000)."),
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/deleted-videos',
            'page': page
        })

        cached_deleted = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_deleted:
            return cached_deleted

        response = redtube_api.getDeletedVideos(
            page=page
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/categories",
    response_model=Dict,
    summary="Retrieve list of video categories",
    description=(
        "Fetches a list of all video categories available on RedTube. "
        "Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with list of categories",
            "content": {
                "application/json": {
                    "example": {
                        "categories": [
                            {"category": "amateur", "url": "https://www.redtube.com/category/amateur"},
                            {"category": "professional", "url": "https://www.redtube.com/category/professional"}
                        ]
                    }
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_categories(
    request: Request,
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/categories'
        })

        cached_categories = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_categories:
            return cached_categories

        response = redtube_api.getCategoriesList()

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/tags",
    response_model=Dict,
    summary="Retrieve list of tags",
    description=(
        "Fetches a list of all tags used for categorizing videos on RedTube. "
        "Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with list of tags",
            "content": {
                "application/json": {
                    "example": {
                        "tags": [
                            {"tag": "Teen", "url": "https://www.redtube.com/tag/teen"},
                            {"tag": "Amateur", "url": "https://www.redtube.com/tag/amateur"}
                        ]
                    }
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_tags(
    request: Request,
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/tags'
        })

        cached_tags = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_tags:
            return cached_tags

        response = redtube_api.getTagList()

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/stars",
    response_model=Dict,
    summary="Retrieve list of stars",
    description=(
        "Fetches a list of all stars (performers) on RedTube. "
        "Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with list of stars",
            "content": {
                "application/json": {
                    "example": {
                        "stars": [
                            {"star": "Abella Danger", "url": "https://www.redtube.com/star/abella-danger"},
                            {"star": "Mia Malkova", "url": "https://www.redtube.com/star/mia-malkova"}
                        ]
                    }
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_stars(
    request: Request,
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/stars'
        })

        cached_stars = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_stars:
            return cached_stars

        response = redtube_api.getStarList()

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/stars-detailed",
    response_model=Dict,
    summary="Retrieve detailed list of stars",
    description=(
        "Fetches a detailed list of stars (performers) on RedTube, including additional metadata such as video count or profile details. "
        "Results are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with detailed list of stars",
            "content": {
                "application/json": {
                    "example": {
                        "stars": [
                            {
                                "star": "Abella Danger",
                                "url": "https://www.redtube.com/star/abella-danger",
                                "video_count": 150,
                                "profile_image": "https://img.redtube.com/stars/abella-danger.jpg"
                            },
                            {
                                "star": "Mia Malkova",
                                "url": "https://www.redtube.com/star/mia-malkova",
                                "video_count": 120,
                                "profile_image": "https://img.redtube.com/stars/mia-malkova.jpg"
                            }
                        ]
                    }
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Error accessing API"}}
            }
        }
    }
)
async def get_redtube_stars_detailed(
    request: Request,
    redtube_api: RedtubeApi = Depends(get_redtube_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/redtube/stars-detailed'
        })

        cached_stars_detailed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_stars_detailed:
            return cached_stars_detailed

        response = redtube_api.getStarDetailedList()

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))