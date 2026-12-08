from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/xhamster",
    tags=["xhamster"],
    responses={404: {"description": "Not found"}}
)



def get_xhamster_api() -> XhamsterApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return XhamsterApi(proxies=proxy, headers=config.HEADERS)


@router.get(
    "/video-information",
    summary="Retrieve detailed information about a specific xHamster video",
    description="""
    Fetches comprehensive metadata for a given xHamster video URL. The endpoint scrapes details such as the video title, views, rating, tags, author information (name, avatar, subscribers, URL), likes, dislikes, related videos, comments, video URL, and embed URL. Results are cached to improve performance for repeated requests.
    
    **Note**: The provided URL must be a valid xHamster video URL. Invalid URLs will result in a 400 error.
    """,
    responses={
        200: {
            "description": "Successful response with video information",
            "content": {
                "application/json": {
                    "example": {
                        "title": "Asian Angel 17035",
                        "views": "5,126,105",
                        "rating": "100%",
                        "tags": [
                            "Japanese",
                            "Amateur",
                            "Asian",
                            "Babe",
                            "Blowjob",
                            "Cumshot",
                            "Eating Pussy",
                            "HD Videos",
                            "In Japanese",
                            "Teen",
                            "Hottest",
                            "Very very Hot",
                            "Hot",
                            "All Hot",
                            "Teens",
                            "Pussies",
                            "Slut",
                            "Any Hot"
                        ],
                        "author": {
                            "name": "kazmaxa",
                            "avatar": "https://example.com/avatar.jpg",
                            "subscribers": "75.3K",
                            "url": "https://xhamster.com/users/kazmaxa"
                        },
                        "likes": "18,445",
                        "dislikes": "79",
                        "video_url": "https://xhamster.com/videos/asian-angel-17035-xhV5E6r",
                        "embed_url": "https://xhamster.com/embed/xhV5E6r",
                        "hd_url": "https://cdn.xhamster.com/.../video.mp4",
                        "sd_url": "https://cdn.xhamster.com/.../video.mp4",
                        "related_videos": [
                            {
                                "title": "Desi Village girl tight pussy outdoor xxx video",
                                "thumbnail_url": "https://cdn.xhamster.com/.../thumb.jpg",
                                "video_url": "https://xhamster.com/videos/desi-village-...",
                                "views": "46.5M"
                            }
                        ],
                        "comments": [
                            {
                                "username": "Pinkikhatun",
                                "url": "https://xhamster.com/users/pinkikhatun",
                                "comment_text": "Fuck my fvrt",
                                "like_count": "18",
                                "date_posted": "1 year ago"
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
                    "example": {"detail": "Invalid xHamster URL or failed to fetch data"}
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
        description="The full xHamster video URL to scrape information from. Example: https://xhamster.com/videos/asian-angel-17035-xhV5E6r",
        example="https://xhamster.com/videos/asian-angel-17035-xhV5E6r",
        min_length=1
    ),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)):
    """
    Retrieve detailed metadata for a specific xHamster video.

    Parameters:
    - **video_url**: A valid xHamster video URL (e.g., https://xhamster.com/videos/asian-angel-17035-xhV5E6r).
    - **request**: FastAPI request object for logging purposes.

    Returns:
    - A dictionary containing video metadata including title, views, rating, tags, author details, likes, dislikes, related videos, comments, video URL, and embed URL.

    Raises:
    - **HTTPException (400)**: If the provided URL is invalid or scraping fails.
    - **HTTPException (500)**: If an unexpected server error occurs.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/xhamster/video-information',
            'video_url': video_url
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        video_info = xh_api.scrape_video_information(video_url)
        set_cache(config.INFORMATION_CACHE, cache_key, video_info)
        return video_info

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Invalid xHamster URL or failed to fetch data: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get(
    "/videos",
    summary="Retrieve a list of videos from xHamster with filters and pagination",
    description="""
    Fetches a list of videos from xHamster based on filters like category, quality, sort, etc.
    
    **Filtering Rules**:
    - Default: Trending videos (main page).
    - Category: 'hd', '4k', 'vr' (path: /hd, /4k, /vr).
    - Full length: Adds '/full-length' to URL (e.g., /hd/full-length).
    - Sort: 'newest' (/newest), 'best' (/best/<period>), 'most-viewed' (/most-viewed/<period>), 'most-commented' (/most-commented/<period>).
    - Period: 'weekly' (default), 'monthly', 'daily', 'year-2025'.
    - Quality: Query param ?quality=1080p etc. (for hd/vr).
    - FPS: ?fps=30 etc.
    - Duration: ?min-duration=10&max-duration=30.
    - VR-specific: ?angle=180&dimension=3d.
    - Pagination: /<page> if page >1.
    
    Results are cached for repeated queries.
    """,
    responses={
        200: {
            "description": "List of videos with metadata",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "id": 20702406,
                            "duration": 519,
                            "created": 1626638722,
                            "title": "Best Of Both Worlds - Vol 18 - Female Sluts Only",
                            "thumb_id": 2,
                            "video_type": "video",
                            "page_url": "https://xhamster.com/videos/best-of-both-worlds-vol-18-female-sluts-only-xh6WDfc",
                            "thumb_url": "https://ic-vt-nss.xhcdn.com/a/OThlOTYwN2IzOTFkODRhMmFhYTc2Zjg0NjM3NWZjMzQ/s(w:526,h:298),webp/020/702/406/526x298.2.webp",
                            "image_url": "https://ic-vt-nss.xhcdn.com/a/ZTY4OWU3NTM3MWY2YzNjNjljZWY1ODM5NGUzZDNlZjI/s(w:1280,h:720),webp/020/702/406/1280x720.2.jpg",
                            "preview_thumb_url": "https://thumb-nss.xhcdn.com/a/F96dPg_PgeG9yCEbp1cFhg/020/702/406/16x9.2.jpg",
                            "sprite_url": "https://thumb-v6.xhcdn.com/a/c5sGzLM06gVY8wRKgMZ25A/020/702/406/240x135.s.jpg",
                            "trailer_url": "https://thumb-v6.xhcdn.com/a/1cpGhjWFQEvsnjCHVxfiBw/020/702/406/526x298.78.t.webm",
                            "views": 1266142,
                            "is_watched": True
                        }
                    ]
                }
            }
        },
        400: {
            "description": "Invalid parameters or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to fetch videos"}
                }
            }
        },
        500: {
            "description": "Internal server error"
        }
    },
    tags=["Videos List"]
)
async def get_videos(
    request: Request,
    page: int = Query(1, ge=1, description="Page number for pagination"),
    category: str = Query('', description="Category: 'hd', '4k', 'vr'"),
    quality: str = Query('', description="Quality: '1080p', '1440p', '1920p' etc."),
    fps: int = Query(None, description="FPS: 30, 60 etc."),
    sort: str = Query('', description="Sort: 'newest', 'best', 'most-viewed', 'most-commented'"),
    period: str = Query('weekly', description="Period: 'weekly', 'monthly', 'daily', 'year-2025'"),
    full_length: bool = Query(False, description="Full length videos"),
    min_duration: int = Query(None, description="Min duration (minutes)"),
    max_duration: int = Query(None, description="Max duration (minutes)"),
    angle: int = Query(None, description="VR angle: 180, 360"),
    dimension: str = Query(None, description="VR dimension: '2d', '3d'"),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)):
    try:
        cache_key = generate_cache_key({
            'route': '/xhamster/videos',
            'page': page,
            'category': category,
            'quality': quality,
            'fps': fps,
            'sort': sort,
            'period': period,
            'full_length': full_length,
            'min_duration': min_duration,
            'max_duration': max_duration,
            'angle': angle,
            'dimension': dimension
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        videos = xh_api.scrape_videos(
            page=page,
            category=category,
            quality=quality,
            fps=fps,
            sort=sort,
            period=period,
            full_length=full_length,
            min_duration=min_duration,
            max_duration=max_duration,
            angle=angle,
            dimension=dimension
        )

        if not videos:
            raise ValueError("No videos found or failed to scrape")

        set_cache(config.INFORMATION_CACHE, cache_key, videos)
        return videos

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Failed to fetch videos: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get(
    "/search",
    summary="Search xHamster videos with advanced filtering and pagination",
    description="""
    Searches xHamster for videos based on a query with advanced filtering options.

    **Filtering Rules**:
    - **Query**: Required search term (e.g., 'boobs'). Spaces are replaced with '+' in the URL.
    - **Orientations**: Filter by orientation ('straight', 'gay', 'shemale'). Default: ['straight']. Multiple values are comma-separated (e.g., ?orientations=straight,gay).
    - **Categories**: Filter by categories (e.g., 'en', 'american', 'big-ass'). Spaces in category names are replaced with dashes (e.g., 'big-ass'). Multiple categories are comma-separated (e.g., ?cats=en,american,big-ass).
      - Available categories: 'en', 'american', 'big-tits', 'ass', 'big-ass', 'amateur', 'teen', 'homemade', 'creampie', 'big-cock', 'african', 'blowjob', 'milf', 'bbc', 'black', 'compilation', 'pov', 'threesome', 'pussy', 'latina'.
    - **Quality**: Filter by video quality ('720p', '1080p', '2160p', '1440p', '1920p'). Added as ?quality=<value>.
    - **FPS**: Filter by frames per second (30, 60). Added as ?fps=<value>.
    - **Sort**: Sort results by 'relevance' (default), 'newest', 'views', 'best', 'longest'. Added as ?sort=<value>.
    - **Date**: Filter by upload date ('latest', 'weekly', 'monthly', 'yearly'). Added as ?date=<value>.
    - **Full Length**: If True, filters for full-length videos (?length=full).
    - **Duration**: Filter by minimum (?min-duration=<value>) and maximum (?max-duration=<value>) duration in minutes.
    - **VR Filters**: 
      - **vr_only**: If True, filters for VR videos only (?format=vr).
      - **angle**: VR angle (180, 360). Added as ?angle=<value>.
      - **dimension**: VR dimension ('2d', '3d'). Added as ?dimension=<value>.
    - **Pagination**: Page number added as ?page=<value> if >1.
    - **URL Example**: https://xhamster.com/search/boobs?orientations=straight,gay&cats=big-tits,amateur&quality=1080p&sort=newest&date=weekly&length=full&min-duration=2&max-duration=30

    Results are cached for repeated queries.
    """,
    responses={
        200: {
            "description": "Search results with videos, pagination, filters, and suggestions",
            "content": {
                "application/json": {
                    "example": {
                        "videos": [
                            {
                                "id": 27494844,
                                "duration": 492,
                                "created": 1757812872,
                                "title": "3-Way Porn - A busty blonde and horny brunette gat nailed hard",
                                "video_type": "video",
                                "page_url": "https://xhamster.com/videos/3-way-porn-a-busty-blonde-and-horny-brunette-gat-nailed-hard-xhIkTyg",
                                "thumb_url": "https://ic-vt-nss.xhcdn.com/.../526x298.221.webp",
                                "image_url": "https://ic-vt-nss.xhcdn.com/.../2560x1440.221.webp",
                                "preview_thumb_url": "https://thumb-nss.xhcdn.com/.../16x9.221.webp",
                                "sprite_url": "https://thumb-v4.xhcdn.com/.../526x298.s.webp",
                                "trailer_url": "https://thumb-v4.xhcdn.com/.../526x298.85.t.av1.mp4",
                                "views": 0,
                                "is_watched": False
                            }
                        ],
                        "pagination": {
                            "active": 1,
                            "next": 2,
                            "prev": 0,
                            "minPage": 1,
                            "maxPage": 6,
                            "maxPages": 80,
                            "pageLinkTemplate": "https://xhamster.com/search/boobs?orientations=straight%2Cshemale&sort=newest&min-duration=2&max-duration=30&page={#}",
                            "pageLinkFirst": "https://xhamster.com/search/boobs?orientations=straight%2Cshemale&sort=newest&min-duration=2&max-duration=30"
                        },
                        "filters": {
                            "orientationsSelectorProps": {
                                "label": "Search in orientations",
                                "items": [
                                    {"value": "straight", "label": "Straight"},
                                    {"value": "gay", "label": "Gay"},
                                    {"value": "shemale", "label": "Transgender"}
                                ],
                                "values": ["straight", "shemale"]
                            }
                        },
                        "suggestions": [
                            {
                                "text": "Indian Big Boobs",
                                "link": "https://xhamster.com/search/indian+big+boobs?orientations=straight%2Cshemale&sort=newest&min-duration=2&max-duration=30",
                                "id": 17443
                            }
                        ],
                        "total_results": 1259396
                    }
                }
            }
        },
        400: {
            "description": "Invalid parameters or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Search query is required or failed to fetch data"}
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
    tags=["Search Videos"]
)
async def search_videos(
    request: Request,
    query: str = Query(..., description="Search term (e.g., 'boobs')", min_length=1),
    page: int = Query(1, ge=1, description="Page number for pagination"),
    orientations: List[str] = Query(['straight'], description="Orientations: 'straight', 'gay', 'shemale'"),
    categories: List[str] = Query(None, description="Categories: 'en', 'american', 'big-tits', 'ass', 'big-ass', 'amateur', 'teen', 'homemade', 'creampie', 'big-cock', 'african', 'blowjob', 'milf', 'bbc', 'black', 'compilation', 'pov', 'threesome', 'pussy', 'latina'"),
    quality: str = Query('', description="Quality: '720p', '1080p', '2160p', '1440p', '1920p'"),
    fps: int = Query(None, description="FPS: 30, 60"),
    sort: str = Query('relevance', description="Sort: 'relevance', 'newest', 'views', 'best', 'longest'"),
    date: str = Query('', description="Date filter: 'latest', 'weekly', 'monthly', 'yearly'"),
    full_length: bool = Query(False, description="Full length videos only"),
    min_duration: int = Query(None, description="Min duration (minutes)"),
    max_duration: int = Query(None, description="Max duration (minutes)"),
    angle: int = Query(None, description="VR angle: 180, 360"),
    dimension: str = Query(None, description="VR dimension: '2d', '3d'"),
    vr_only: bool = Query(False, description="VR videos only"),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)):
    try:
        cache_key = generate_cache_key({
            'route': '/xhamster/search-videos',
            'query': query,
            'page': page,
            'orientations': orientations,
            'categories': categories,
            'quality': quality,
            'fps': fps,
            'sort': sort,
            'date': date,
            'full_length': full_length,
            'min_duration': min_duration,
            'max_duration': max_duration,
            'angle': angle,
            'dimension': dimension,
            'vr_only': vr_only
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        search_results = xh_api.scrape_search_videos(
            query=query,
            page=page,
            orientations=orientations,
            categories=categories,
            quality=quality,
            fps=fps,
            sort=sort,
            date=date,
            full_length=full_length,
            min_duration=min_duration,
            max_duration=max_duration,
            angle=angle,
            dimension=dimension,
            vr_only=vr_only
        )

        if not search_results['videos'] and search_results['total_results'] == 0:
            raise ValueError("No videos found or failed to scrape")

        set_cache(config.INFORMATION_CACHE, cache_key, search_results)
        return search_results

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Search query is required or failed to fetch data: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get(
    "/pornstar-information",
    summary="Retrieve information about a specific xHamster pornstar with pagination",
    description="""
    Fetches comprehensive metadata for a given xHamster pornstar, including personal details, moments, recommended videos, trending videos, and pagination information.

    **Parameters**:
    - **pornstar_name**: Required, e.g., 'alyx-star'. Spaces are replaced with dashes in the URL.
    - **page**: Page number for pagination (default: 1). Added as ?page=<value> if >1.
    - **URL Example**: https://xhamster.com/pornstars/alyx-star?page=2

    Results are cached for repeated queries.
    """,
    responses={
        200: {
            "description": "Successful response with pornstar information",
            "content": {
                "application/json": {
                    "example": {
                        "pornstar_info": {
                            "name": "Alyx Star",
                            "country": "us",
                            "translated_country_name": "United States",
                            "views": 819278168,
                            "video_count": 187,
                            "avatar": "https://ic-tt-nss.xhcdn.com/a/ZDYyZjY1ZjAzOGJlMjRjODU5YjBhZmJmYTNlOTRhMDM/webp/000/098/443/avatar1.jpg.v1643986017",
                            "subscribers": 187139,
                            "rating": 1,
                            "related_pornstars_url": "https://xhamster.com/pornstars/all/countries/us",
                            "fan_club_link": "https://xhamster.com/fh/out?url=https%3A%2F%2Ffaphouse.com%2F..."
                        },
                        "moments": [
                            {
                                "id": 25935133,
                                "title": "Alyx Star's Big Tits Are the Game Winner",
                                "thumb_url": "https://ic-vt-nss.xhcdn.com/.../025/935/133/orig.5.jpg",
                                "image_url": "https://ic-vt-nss.xhcdn.com/.../025/935/133/orig.5.jpg",
                                "page_url": "https://xhamster.com/moments/alyx-star-s-big-tits-xhwDL1I",
                                "views": 12087,
                                "trailer_url": "https://thumb-v3.xhcdn.com/.../025/935/133/350x620.webm",
                                "moment_as_video": True
                            }
                        ],
                        "trending_videos": [
                            {
                                "id": 23164615,
                                "title": "Never Have I Ever",
                                "duration": 1734,
                                "thumb_url": "https://ic-vt-nss.xhcdn.com/.../023/164/615/526x298.227.webp",
                                "image_url": "https://ic-vt-nss.xhcdn.com/.../023/164/615/2560x1440.227.webp",
                                "page_url": "https://xhamster.com/videos/never-have-i-ever-xhBKrD7",
                                "views": 65749703,
                                "trailer_url": "https://thumb-v5.xhcdn.com/.../023/164/615/526x298.88.t.av1.mp4",
                                "has_producer_badge": True
                            }
                        ],
                        "pagination": {
                            "current_page": 1,
                            "last_page": 5,
                            "page_link_template": "https://xhamster.com/pornstars/alyx-star?page={#}",
                            "page_link_first": "https://xhamster.com/pornstars/alyx-star"
                        }
                    }
                }
            }
        },
        400: {
            "description": "Invalid pornstar name or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Pornstar name is required or failed to fetch data"}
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
    tags=["Pornstar Information"]
)
async def get_pornstar_information(
    request: Request,
    pornstar_name: str = Query(..., description="Pornstar name (e.g., 'alyx-star')", min_length=1),
    page: int = Query(1, ge=1, description="Page number for pagination"),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)):
    try:
        cache_key = generate_cache_key({
            'route': '/xhamster/pornstar-information',
            'pornstar_name': pornstar_name,
            'page': page
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        pornstar_info = xh_api.scrape_pornstar_information(
            pornstar_name=pornstar_name,
            page=page
        )

        if not pornstar_info['pornstar_info']:
            raise ValueError("No pornstar information found or failed to scrape")

        set_cache(config.INFORMATION_CACHE, cache_key, pornstar_info)
        return pornstar_info

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Pornstar name is required or failed to fetch data: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")
    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Pornstar name is required or failed to fetch data: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")
    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Pornstar name is required or failed to fetch data: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get(
    "/photo-categories",
    summary="Retrieve photo categories from xHamster with optional letter filter and limit",
    description="""
    Fetches a list of photo categories from xHamster, optionally filtered by a specific letter. Returns categories with details like ID, name, URL, hint, flag, and pagination information. Results are cached for repeated queries.

    **Parameters**:
    - **letter**: Optional letter to filter categories (e.g., 'A', 'B', '#'). If not provided, fetches all categories.
    - **limit**: Number of categories to return (default: 100). Use 'all' to return all available categories.
    - **URL Example**: https://xhamster.com/photos/categories-a (for letter 'A') or https://xhamster.com/photos/categories (for all categories).

    **Note**: Invalid letter inputs or limit values will return an empty category list.
    """,
    responses={
        200: {
            "description": "Successful response with photo categories",
            "content": {
                "application/json": {
                    "example": {
                        "categories": [
                            {
                                "id": 274,
                                "name": "18 Year Old",
                                "url": "https://xhamster.com/photos/categories/18-year-old",
                                "hint": "null",
                                "flag": "null",
                            },
                            {
                                "id": 273,
                                "name": "69",
                                "url": "https://xhamster.com/photos/categories/69",
                                "hint": "null",
                                "flag": "null",
                            }
                        ],
                        "letter_links": {
                            "#": "https://xhamster.com/photos/categories-0",
                            "A": "https://xhamster.com/photos/categories-a",
                            "B": "https://xhamster.com/photos/categories-b"
                        },
                        "page_info": {
                            "content_type": "photo",
                            "page_title": "Porn Photo Categories",
                            "orientation": "straight",
                            "current_lang": "en"
                        }
                    }
                }
            }
        },
        400: {
            "description": "Invalid letter or limit parameter or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to fetch photo categories"}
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
    tags=["Photo Categories"]
)
async def get_photo_categories(
    request: Request,
    letter: str = Query('', description="Optional letter to filter categories (e.g., 'A', 'B', '#')"),
    limit: str = Query('100', description="Number of categories to return (default: 100) or 'all' for all categories"),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)):
    try:
        cache_key = generate_cache_key({
            'route': '/xhamster/photo-categories',
            'letter': letter,
            'limit': limit
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        categories = xh_api.scrape_photo_categories(letter=letter)

        if not categories['categories']:
            raise ValueError("No categories found or failed to scrape")

        # Apply limit to categories
        if limit.lower() != 'all':
            try:
                limit_int = int(limit)
                if limit_int <= 0:
                    raise ValueError("Limit must be a positive integer or 'all'")
                categories['categories'] = categories['categories'][:limit_int]
            except ValueError:
                raise ValueError("Invalid limit value; must be a positive integer or 'all'")

        set_cache(config.INFORMATION_CACHE, cache_key, categories)
        return categories

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Failed to fetch photo categories: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get(
    "/category-results",
    summary="Retrieve photo gallery results for a specific xHamster category",
    description="""
    Fetches photo gallery results for a given xHamster category, including gallery items, related videos, and pagination information.
    
    **Parameters**:
    - **category**: Required category name (e.g., 'algerian'). Spaces are replaced with dashes in the URL.
    - **page**: Page number for pagination (default: 1). Appended as /<page> if >1.
    - **orientation**: Orientation filter ('straight', 'gay', 'shemale'). Default: 'straight'.
    - **URL Example**: https://xhamster.com/photos/categories/algerian/2
    
    Results are cached for repeated queries.
    """,
    responses={
        200: {
            "description": "Successful response with category results",
            "content": {
                "application/json": {
                    "example": {
                        "galleries": [
                            {
                                "id": 16259767,
                                "link": "https://xhamster.com/photos/gallery/skhounaaa-grvvv-batniyaa-9a7baa-16259767",
                                "title": "Skhounaaa grvvv batniyaa 9a7baa",
                                "imgSrc": "https://ic-ph-nss.xhcdn.com/a/NjExZGYxOTA3MzgzNmM1ZjA5OGMyZWYzODMwMTc5M2M/webp/000/517/377/745_1000.jpg",
                                "photosCount": 6,
                                "views": 60000,
                                "isGeoBlocked": False,
                                "author": "null",
                                "isBlurred": False,
                                "accessText": "null",
                                "isPublic": True
                            }
                        ],
                        "related_videos": [
                            {
                                "id": 12775878,
                                "duration": 47,
                                "created": 1572796516,
                                "title": "Syrien Guy fuck algerien 9ahba",
                                "thumbURL": "https://ic-vt-nss.xhcdn.com/a/ZTIyZjk1ZmM0ODAyZmUwYzBmNDg0MmJhMTFkNTdjMTE/s(w:526,h:298),webp/012/775/878/526x298.4.webp",
                                "pageURL": "https://xhamster.com/videos/syrien-guy-fuck-algerien-9ahba-12775878",
                                "views": 2728945
                            }
                        ],
                        "pagination": {
                            "currentPageNumber": 1,
                            "lastPageNumber": 1,
                            "pageLinkTemplate": "https://xhamster.com/photos/categories/algerian/{#}",
                            "pageLinkFirst": "https://xhamster.com/photos/categories/algerian"
                        },
                        "page_info": {
                            "title": "Algerian Porn Pics",
                            "flagName": "DZ",
                            "isDesktop": True,
                            "pageType": "photosTagPage"
                        }
                    }
                }
            }
        },
        400: {
            "description": "Invalid category or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Category is required or failed to fetch data"}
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
    tags=["Category Results"]
)
async def get_category_results(
    request: Request,
    category: str = Query(..., description="Category name (e.g., 'algerian')", min_length=1),
    page: int = Query(1, ge=1, description="Page number for pagination"),
    orientation: str = Query('straight', description="Orientation: 'straight', 'gay', 'shemale'"),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)):
    try:
        cache_key = generate_cache_key({
            'route': '/xhamster/category-results',
            'category': category,
            'page': page,
            'orientation': orientation
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        category_results = xh_api.scrape_category_results(
            category=category,
            page=page,
            orientation=orientation
        )

        if not category_results['galleries']:
            raise ValueError("No galleries found or failed to scrape")

        set_cache(config.INFORMATION_CACHE, cache_key, category_results)
        return category_results

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Category is required or failed to fetch data: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get(
    "/gallery-information",
    summary="Retrieve detailed information about a specific xHamster gallery",
    description="""
    Fetches comprehensive metadata for a given xHamster gallery URL. The endpoint scrapes details such as the gallery title, views, rating, tags, author information (name, avatar, subscribers, URL), likes, dislikes, photos, related galleries, and related videos. Results are cached to improve performance for repeated requests.
    
    **Note**: The provided URL must be a valid xHamster gallery URL. Invalid URLs will result in a 400 error.
    """,
    responses={
        200: {
            "description": "Successful response with gallery information",
            "content": {
                "application/json": {
                    "example": {
                        "title": "Blonde big tits mom",
                        "views": "7,957",
                        "rating": "96%",
                        "tags": [
                            "69",
                            "Anal",
                            "Ass Licking",
                            "Big Tits Mom",
                            "Biggest Tits",
                            "Blonde Big Tits",
                            "Blowjob",
                            "Cougar",
                            "MILF",
                            "Pornstar",
                            "Ass Fucking",
                            "Cum"
                        ],
                        "author": {
                            "name": "BestPorn85",
                            "avatar": "N/A",
                            "subscribers": "4,136",
                            "url": "https://xhamster.com/users/bestporn85"
                        },
                        "likes": "26",
                        "dislikes": "1",
                        "gallery_url": "https://xhamster.com/photos/gallery/blonde-big-tits-mom-16369503",
                        "photos": [
                            {
                                "id": 518357969,
                                "page_url": "https://xhamster.com/photos/gallery/16369503/518357969",
                                "thumb_url": "https://ic-ph-nss.xhcdn.com/.../969_1000.jpg",
                                "image_url": "https://ic-ph-nss.xhcdn.com/.../969_1000.jpg",
                                "height": 800,
                                "width": 1200,
                                "alt": "Blonde big tits mom"
                            }
                        ],
                        "related_galleries": [
                            {
                                "id": 16116017,
                                "title": "Slutty MILF sent nudes to stepson by mistake and got fucked",
                                "page_url": "https://xhamster.com/photos/gallery/slutty-milf-sent-nudes-to-stepson-by-mistake-and-got-fucked-16116017",
                                "thumb_url": "https://ic-ph-nss.xhcdn.com/.../540_450.jpg",
                                "views": "204,203"
                            }
                        ],
                        "related_videos": [
                            {
                                "id": 17208960,
                                "title": "Stepmother & Stepson Love Affair pt 1 of 3 - Cory Chase",
                                "page_url": "https://xhamster.com/videos/stepmother-stepson-love-affair-pt-1-of-3-cory-chase-xh19Maa",
                                "thumb_url": "https://ic-vt-nss.xhcdn.com/.../526x298.205.webp",
                                "views": "41,919,351",
                                "duration": 1667,
                                "rating": "99%",
                                "is_hd": False,
                                "is_vr": False
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid gallery URL or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid xHamster gallery URL or failed to fetch data"}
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
    tags=["Gallery Information"]
)
async def get_gallery_information(
    request: Request,
    gallery_url: Union[str, None] = Query(
        default='',
        description="The full xHamster gallery URL to scrape information from. Example: https://xhamster.com/photos/gallery/blonde-big-tits-mom-16369503",
        example="https://xhamster.com/photos/gallery/blonde-big-tits-mom-16369503",
        min_length=1
    ),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)):
    """
    Retrieve detailed metadata for a specific xHamster gallery.

    Parameters:
    - **gallery_url**: A valid xHamster gallery URL (e.g., https://xhamster.com/photos/gallery/blonde-big-tits-mom-16369503).
    - **request**: FastAPI request object for logging purposes.

    Returns:
    - A dictionary containing gallery metadata including title, views, rating, tags, author details, likes, dislikes, photos, related galleries, and related videos.

    Raises:
    - **HTTPException (400)**: If the provided URL is invalid or scraping fails.
    - **HTTPException (500)**: If an unexpected server error occurs.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/xhamster/gallery-information',
            'gallery_url': gallery_url
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        gallery_info = xh_api.scrape_gallery_information(gallery_url)
        set_cache(config.INFORMATION_CACHE, cache_key, gallery_info)
        return gallery_info

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Invalid xHamster gallery URL or failed to fetch data: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")