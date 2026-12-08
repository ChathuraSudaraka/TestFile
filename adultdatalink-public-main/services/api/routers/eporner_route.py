from core import config
from functions import *
from dependencies import verify_api_key, application_logger



router = APIRouter(
    prefix="/eporner",
    tags=["eporner"],
    responses={404: {"description": "Not found"}}
)


def get_eporner_api() -> EpornerApi:

    proxy_url = get_random_proxy(config.PROXIES_FILE)['proxy']
    proxy = {
        'http': proxy_url
    }
    return EpornerApi(proxies=proxy, headers=config.HEADERS)


@router.get("/search")
async def get_eporner_search(
    request: Request,
    query: Union[str, None] = Query('all', description="Search query, e.g., 'teens' or 'anal milf'. Special value 'all' can be used to query for all videos."),
    per_page: Union[int, None] = Query(30, description="Limits the number of results per page. Valid range is (1, 1000)."),
    page: Union[int, None] = Query(1, description="Results page number. Valid range is (1, 1000000) but no more than total_pages received in response."),
    thumbsize: Union[str, None] = Query('medium', description="Thumbnails size. Valid values: 'small', 'medium', 'big'."),
    order: Union[str, None] = Query('latest', description="How results should be sorted. Valid values: 'latest', 'longest', 'shortest', 'top-rated', 'most-popular', 'top-weekly', 'top-monthly'."),
    gay: Union[int, None] = Query(0, description="Should results include gay content? Valid values: 0 (gay content not included), 1 (gay content included), 2 (only gay content)."),
    lq: Union[int, None] = Query(1, description="Should results include content marked as low quality? Valid values: 0 (low quality content not included), 1 (low quality content included), 2 (only low quality)."),
    search_format: Union[str, None] = Query('json', description="How results should be formatted? Valid values: 'json', 'xml'."),
    ep_api: EpornerApi = Depends(get_eporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    """
    Retrieves search results from a specified query.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/eporner/search',
            'query': query,
            'per_page': per_page,
            'page': page,
            'thumbsize': thumbsize,
            'order': order,
            'gay': gay,
            'lq': lq,
            'search_format': search_format
        })

        cached_search = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_search:
            return cached_search

        response = ep_api.search(
            query=query.strip(),
            per_page=per_page,
            page=page,
            thumbsize=thumbsize.strip(),
            order=order.strip(),
            gay=gay,
            lq=lq,
            search_format=search_format.strip()
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/video")
async def get_eporner_video_by_id(
    request: Request,
    video_id: str = Query(..., description="A string representing the gallery to scrape images from."),
    thumbsize: Union[str, None] = Query('medium', description="Thumbnails size. Valid values: 'small', 'medium', 'big'."),
    search_format: Union[str, None] = Query('json', description="How results should be formatted? Valid values: 'json', 'xml'."),
    ep_api: EpornerApi = Depends(get_eporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    """
    Retrieves image links from a specified gallery.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/eporner/video',
            'video_id': video_id,
            'thumbsize': thumbsize,
            'search_format': search_format
        })

        cached_video = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_video:
            return cached_video

        response = ep_api.search_video_by_id(
            video_id=video_id.strip(),
            thumbsize=thumbsize.strip(),
            search_format=search_format.strip()
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/model-information")
async def get_eporner_model_information(
    request: Request,
    model_name: str = Query(..., description="Model name. (e.g. Abella Danger)"),
    ep_api: EpornerApi = Depends(get_eporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    """
    Retrieves model information
    """
    try:
        cache_key = generate_cache_key({
            'route': '/eporner/model-information',
            'model_name': model_name
        })

        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        response = ep_api.get_model_information(
            model_name=model_name
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/video-information",
    response_model=Dict,
    summary="Retrieve detailed information about a video",
    description=(
        "Fetches comprehensive metadata for a video from Eporner using either a video ID or URL. "
        "Includes details such as title, thumbnail, duration, resolution, uploader, views, likes, "
        "dislikes, comments, description, embed URL, raw MP4 URLs, download links, related content, "
        "and actors. Responses are cached to improve performance for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with video metadata",
            "content": {
                "application/json": {
                    "example": {
                        "title": "Example Video Title",
                        "thumbnail": "https://static-ca-cdn.eporner.com/thumbs/example.jpg",
                        "duration": "80min",
                        "frame_rate": "60fps",
                        "resolution": "720p",
                        "uploader": {
                            "name": "uploader_name",
                            "url": "https://www.eporner.com/profile/uploader_name/"
                        },
                        "views": "1669761",
                        "likes": "4068",
                        "dislikes": "656",
                        "comments": "12",
                        "description": "Video description...",
                        "embed_url": "https://www.eporner.com/embed/video_id/",
                        "raw_mp4_urls": {
                            "720p_h264": "https://www.eporner.com/dload/video_id/720/..."
                        },
                        "download_links": {
                            "720p_h264": {
                                "url": "https://www.eporner.com/dload/video_id/720/...",
                                "size": "182.87 MB"
                            }
                        },
                        "related_content": [
                            {
                                "title": "Related Video",
                                "url": "https://www.eporner.com/video-related_id/...",
                                "thumbnail": "https://static-ca-cdn.eporner.com/thumbs/related.jpg",
                                "duration": "69:55",
                                "rating": "85%",
                                "views": "750299"
                            }
                        ],
                        "video_id": "video_id",
                        "url": "https://www.eporner.com/video-video_id/...",
                        "actors": [
                            {
                                "name": "Actor Name",
                                "url": "https://www.eporner.com/pornstar/actor-name/"
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid video ID or URL provided",
            "content": {
                "application/json": {"example": {"message": "No video ID or URL provided", "code": 400}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch video page"}}
            }
        }
    }
)
async def get_eporner_video_information(
    request: Request,
    video_id: str = Query(
        ...,
        description=(
            "The video identifier. Can be either a video ID (e.g., 'X6Ht8wRCqtO') or a full URL "
            "(e.g., 'https://www.eporner.com/video-X6Ht8wRCqtO/...')."
        ),
        example="X6Ht8wRCqtO"
    ),
    ep_api: EpornerApi = Depends(get_eporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieve detailed metadata for an Eporner video.

    This endpoint fetches information about a specific video using the provided video ID or URL.
    The response includes comprehensive metadata such as the video's title, thumbnail, duration,
    frame rate, resolution, uploader details, view count, likes, dislikes, comment count,
    description, embed URL, raw MP4 URLs, download links with sizes, related videos, and associated
    actors. The data is cached to optimize performance for subsequent requests with the same
    video ID.

    Args:
        request (Request): The incoming HTTP request object.
        video_id (str): The video ID or full URL of the video page.
        ep_api (EpornerApi): Dependency providing the Eporner API client for scraping.

    Returns:
        Dict: A dictionary containing the video metadata with the following keys:
            - title (str): The title of the video.
            - thumbnail (str): URL to the video's thumbnail image.
            - duration (str): Video duration (e.g., '80min' or 'MM:SS').
            - frame_rate (str): Frame rate of the video (e.g., '60fps').
            - resolution (str): Video resolution (e.g., '720p').
            - uploader (Dict): Dictionary with 'name' and 'url' of the uploader.
            - views (str): Number of views.
            - likes (str): Number of likes.
            - dislikes (str): Number of dislikes.
            - comments (str): Number of comments.
            - description (str): Video description.
            - embed_url (str): URL for embedding the video.
            - raw_mp4_urls (Dict): Dictionary mapping quality and codec to raw MP4 URLs.
            - download_links (Dict): Dictionary mapping quality and codec to download URLs and sizes.
            - related_content (List[Dict]): List of related videos with title, URL, thumbnail, etc.
            - video_id (str): The video ID.
            - url (str): The canonical URL of the video page.
            - actors (List[Dict]): List of actors with 'name' and 'url'.

    Raises:
        HTTPException: 
            - 400: If the video ID or URL is invalid or missing.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Generate cache key based on route and video_id
        cache_key = generate_cache_key({
            'route': '/eporner/video-information',
            'video_id': video_id
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch video information using the Eporner API
        response = ep_api.get_video_information(video_id=video_id)

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/gifs",
    response_model=Dict,
    summary="Retrieve list of GIF galleries from Eporner",
    description=(
        "Fetches a list of GIF galleries from Eporner's porn-gifs section, including pagination and sorting options. "
        "Each gallery entry includes important details like title, preview GIF URL, gallery URL, size, dimensions, and more. "
        "Responses are cached for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with GIF galleries metadata",
            "content": {
                "application/json": {
                    "example": {
                        "description": "Porn GIFs are hot, sexy and very addictive animations...",
                        "gifs": [
                            {
                                "id": "pf1757234",
                                "style": "grid-row-end: span 18;",
                                "gallery_size": 15,
                                "gallery_url": "https://www.eporner.com/gallery/YbkOW7YzB1B/My-hot-collection/",
                                "gif_url": "https://static-ca-cdn.eporner.com/gallery/1B/zB/YbkOW7YzB1B/34285447-bdsmlr-11653258-p7cdhuqwyl_296x1000.gif",
                                "alt": "amateur photo My hot collection",
                                "title_attr": "amateur photo My hot collection",
                                "width": "296",
                                "height": "247",
                                "title": "My hot collection"
                            }
                        ],
                        "current_page": 1,
                        "has_next": True
                    }
                }
            }
        },
        400: {
            "description": "Invalid sort or page provided",
            "content": {
                "application/json": {"example": {"message": "Invalid sort", "code": 400}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch GIFs page"}}
            }
        }
    }
)
async def get_eporner_gifs(
    request: Request,
    sort: str = Query(
        'recent',
        description="Sorting option for GIFs. Valid values: 'recent', 'viewed', 'rated'.",
        example="viewed"
    ),
    page: int = Query(
        1,
        ge=1,
        description="Page number for pagination.",
        example=2
    ),
    ep_api: EpornerApi = Depends(get_eporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieve a list of GIF galleries from Eporner's porn-gifs section.

    This endpoint fetches a paginated and sorted list of GIF galleries, extracting important information
    such as gallery titles, preview GIF URLs, gallery sizes, dimensions, and pagination details.
    The data is cached to optimize performance for subsequent requests with the same parameters.

    Args:
        request (Request): The incoming HTTP request object.
        sort (str): Sorting criterion ('recent', 'viewed', 'rated').
        page (int): Page number (starting from 1).
        ep_api (EpornerApi): Dependency providing the Eporner API client for scraping.

    Returns:
        Dict: A dictionary containing the GIF galleries metadata with the following keys:
            - description (str): Category description text.
            - gifs (List[Dict]): List of GIF gallery entries, each with:
                - id (str): Gallery ID (e.g., 'pf1757234').
                - style (str): CSS style (e.g., 'grid-row-end: span 18;').
                - gallery_size (int or None): Number of items in the gallery.
                - gallery_url (str): Full URL to the gallery.
                - gif_url (str): URL to the preview GIF.
                - alt (str): Alt text for the image.
                - title_attr (str): Title attribute for the image.
                - width (str): Image width.
                - height (str): Image height.
                - title (str): Display title.
            - current_page (int): Current page number.
            - has_next (bool): Whether there is a next page.

    Raises:
        HTTPException:
            - 400: If the sort value is invalid.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Generate cache key based on route, sort, and page
        cache_key = generate_cache_key({
            'route': '/eporner/gifs',
            'sort': sort,
            'page': page
        })

        # Check for cached response
        cached_gifs = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_gifs:
            return cached_gifs

        # Fetch GIFs using the Eporner API
        response = ep_api.get_gifs(sort=sort, page=page)

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get(
    "/gif-gallery-information",
    response_model=Dict,
    summary="Retrieve detailed information about a GIF/photo gallery",
    description=(
        "Fetches comprehensive metadata for a gallery from Eporner using the gallery URL. "
        "Includes details such as title, rating, views, uploader, categories, tags, suggested pornstars/categories, "
        "and a list of images with URLs, views, ratings, etc. Responses are cached for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with gallery metadata",
            "content": {
                "application/json": {
                    "example": {
                        "title": "Romi Rain Lost in San Diego Pt 3",
                        "rating_percent": 50,
                        "votes": 0,
                        "views": "426",
                        "photos_count": "328",
                        "uploader": {
                            "name": "Aragorn13",
                            "url": "https://www.eporner.com/profile/Aragorn13/"
                        },
                        "upload_date": "2025-10-05",
                        "categories": [
                            {
                                "name": "Cumshot",
                                "url": "https://www.eporner.com/cat/cumshot/"
                            }
                        ],
                        "tags": [
                            {
                                "name": "Diego",
                                "url": "https://www.eporner.com/search/diego/"
                            }
                        ],
                        "suggested_pornstars": [
                            {
                                "id": "4518",
                                "vote": 0,
                                "name": "Romi Rain"
                            }
                        ],
                        "suggested_categories": [
                            {
                                "id": "4",
                                "vote": 0,
                                "name": "Cumshot"
                            }
                        ],
                        "images": [
                            {
                                "id": "pf34286911",
                                "style": "grid-row-end: span 14;",
                                "index": 0,
                                "photo_url": "https://www.eporner.com/photo/mlTvXidnHYJ/1-795/",
                                "img_url": "https://static-ca-cdn.eporner.com/gallery/aB/8n/cEdMClg8naB/34286911-romi-rain-lost-in-san-diego-pt-3-1-795_296x1000.jpg",
                                "alt": "amateur photo 1_795",
                                "title_attr": "amateur photo 1_795",
                                "width": "296",
                                "height": "197",
                                "views": "20",
                                "rating": "50%"
                            }
                        ],
                        "gallery_id": "cEdMClg8naB",
                        "url": "https://www.eporner.com/gallery/cEdMClg8naB/Romi-Rain-Lost-in-San-Diego-Pt-3/"
                    }
                }
            }
        },
        400: {
            "description": "Invalid gallery URL provided",
            "content": {
                "application/json": {"example": {"error": "Invalid gallery URL", "code": 400}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch gallery page"}}
            }
        }
    }
)
async def get_eporner_gif_gallery_information(
    request: Request,
    gallery_url: str = Query(
        ...,
        description="The gallery URL (e.g., 'https://www.eporner.com/gallery/cEdMClg8naB/Romi-Rain-Lost-in-San-Diego-Pt-3/').",
        example="https://www.eporner.com/gallery/cEdMClg8naB/Romi-Rain-Lost-in-San-Diego-Pt-3/"
    ),
    ep_api: EpornerApi = Depends(get_eporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieve detailed metadata for an Eporner GIF/photo gallery.

    This endpoint fetches information about a specific gallery using the provided URL.
    The response includes comprehensive metadata such as the gallery's title, rating, views,
    uploader details, categories, tags, suggested pornstars/categories, and a list of images
    with URLs, dimensions, views, ratings, etc. The data is cached to optimize performance
    for subsequent requests with the same gallery URL.

    Args:
        request (Request): The incoming HTTP request object.
        gallery_url (str): The full URL of the gallery page.
        ep_api (EpornerApi): Dependency providing the Eporner API client for scraping.

    Returns:
        Dict: A dictionary containing the gallery metadata with the following keys:
            - title (str): The title of the gallery.
            - rating_percent (int): Rating percentage.
            - votes (int): Number of votes.
            - views (str): Number of views.
            - photos_count (str): Number of photos/GIFs.
            - uploader (Dict): Dictionary with 'name' and 'url' of the uploader.
            - upload_date (str): Upload date.
            - categories (List[Dict]): List of categories with 'name' and 'url'.
            - tags (List[Dict]): List of tags with 'name' and 'url'.
            - suggested_pornstars (List[Dict]): List of suggested pornstars with 'id', 'vote', 'name'.
            - suggested_categories (List[Dict]): List of suggested categories with 'id', 'vote', 'name'.
            - images (List[Dict]): List of images with 'id', 'style', 'index', 'photo_url', 'img_url',
              'alt', 'title_attr', 'width', 'height', 'views', 'rating'.
            - gallery_id (str): The gallery ID.
            - url (str): The gallery URL.

    Raises:
        HTTPException:
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Generate cache key based on route and gallery_url
        cache_key = generate_cache_key({
            'route': '/eporner/gif-gallery-information',
            'gallery_url': gallery_url
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch gallery information using the Eporner API
        response = ep_api.get_gallery_information(gallery_url=gallery_url)

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))