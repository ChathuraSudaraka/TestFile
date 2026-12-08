from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/tnaflix",
    tags=["tnaflix"],
    responses={404: {"description": "Not found"}}
)


def get_tnaflix_api() -> TnaflixApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return TnaflixApi(proxies=proxy, headers=config.HEADERS)
    
@router.get("/feed")
async def get_tnaflix_feed(
    request: Request,
    page: Union[int, None] = Query(0, description="Page number to scrape (0 for first page). Valid range depends on available pages on TNAFlix."),
    feed_type: str = Query("new", description="Type of feed to scrape. Options: 'new', 'featured', 'toprated'. Defaults to 'new'."),
    duration: str = Query("", description="Duration filter for videos. Options: '', 'short', 'medium', 'long', 'full'. Defaults to no filter."),
    tf_api: TnaflixApi = Depends(get_tnaflix_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Retrieve a feed of videos from TNAFlix.

    This endpoint scrapes video data from TNAFlix based on the specified page number, feed type, and duration filter.
    The response includes details such as title, quality, duration, thumbnail, thumbnail trailer, URL, user profile URL,
    username, views, and likes for each video.

    Args:
        request (Request): The incoming HTTP request.
        page (int, optional): The page number to scrape (0 for the first page). Defaults to 0.
        feed_type (str, optional): The type of feed to scrape ('new', 'featured', 'toprated'). Defaults to 'new'.
        duration (str, optional): Duration filter for videos ('short', 'medium', 'long', 'full'). Defaults to no filter.
        tf_api (TnaflixApi): The TNAFlix API dependency for scraping.

    Returns:
        List[Dict[str, str]]: A list of dictionaries containing video details with the following keys:
            - title: Video title.
            - quality: Video quality (e.g., '720p', '4p').
            - duration: Video duration (e.g., '17:14').
            - thumbnail: URL of the video thumbnail.
            - thumbnail_trailer: URL of the trailer thumbnail.
            - url: URL of the video page.
            - user_profile_url: URL of the uploader's profile.
            - username: Username of the uploader.
            - views: Number of views.
            - likes: Number of likes (or 'N/A' if not available).

    Raises:
        HTTPException: If an error occurs during scraping, returns a 400 status code with the error message.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/tnaflix/feed',
            'page': page,
            'feed_type': feed_type,
            'duration': duration
        })
        
        cached_feed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_feed:
            return cached_feed

        posts = tf_api.scrape_feed(page_number=page, feed_type=feed_type, duration=duration)

        set_cache(config.INFORMATION_CACHE, cache_key, posts)
        return posts
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get("/categories")
async def get_tnaflix_categories(
    request: Request,
    tf_api: TnaflixApi = Depends(get_tnaflix_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Retrieve a list of categories from TNAFlix.

    This endpoint scrapes category data from the TNAFlix categories page, including
    title, image URL, views, and video count for each category.

    Args:
        request (Request): The incoming HTTP request.
        tf_api (TnaflixApi): The TNAFlix API dependency for scraping.

    Returns:
        List[Dict[str, str]]: A list of dictionaries containing category details with the following keys:
            - title: Category title (e.g., 'VR Porn').
            - image: URL of the category thumbnail image.
            - views: Number of views for the category (e.g., '59.5K').
            - video_count: Number of videos in the category (e.g., '232').

    Raises:
        HTTPException: If an error occurs during scraping, returns a 400 status code with the error message.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/tnaflix/categories'
        })
        
        cached_categories = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_categories:
            return cached_categories

        categories = tf_api.scrape_categories()

        set_cache(config.INFORMATION_CACHE, cache_key, categories)
        return categories
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get("/search")
async def get_tnaflix_search(
    request: Request,
    query: str = Query(..., description="Search query for videos (e.g., 'ass'). Required."),
    page: Union[int, None] = Query(1, description="Page number to scrape (1 for first page). Valid range depends on available search result pages on TNAFlix."),
    uploaded_when: str = Query("", description="Filter for upload time. Options: '', 'day', 'week', 'month', 'year'. Defaults to no filter."),
    duration: str = Query("", description="Duration filter for videos. Options: '', 'short', 'medium', 'long', 'full'. Defaults to no filter."),
    tf_api: TnaflixApi = Depends(get_tnaflix_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Retrieve search results from TNAFlix.

    This endpoint scrapes video data from TNAFlix based on the provided search query, page number,
    upload time filter, and duration filter. The response includes details such as title, quality,
    duration, thumbnail, thumbnail trailer, URL, user profile URL, username, views, and likes for each video.

    Args:
        request (Request): The incoming HTTP request.
        query (str): The search query for videos (e.g., 'ass'). Required.
        page (int, optional): The page number to scrape (1 for the first page). Defaults to 1.
        uploaded_when (str, optional): Filter for when videos were uploaded ('day', 'week', 'month', 'year'). Defaults to no filter.
        duration (str, optional): Duration filter for videos ('short', 'medium', 'long', 'full'). Defaults to no filter.
        tf_api (TnaflixApi): The TNAFlix API dependency for scraping.

    Returns:
        List[Dict[str, str]]: A list of dictionaries containing video details with the following keys:
            - title: Video title.
            - quality: Video quality (e.g., '720p', '4p').
            - duration: Video duration (e.g., '17:14').
            - thumbnail: URL of the video thumbnail.
            - thumbnail_trailer: URL of the trailer thumbnail.
            - url: URL of the video page.
            - user_profile_url: URL of the uploader's profile.
            - username: Username of the uploader.
            - views: Number of views.
            - likes: Number of likes (or 'N/A' if not available).

    Raises:
        HTTPException: If an error occurs during scraping, returns a 400 status code with the error message.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/tnaflix/search',
            'query': query,
            'page': page,
            'uploaded_when': uploaded_when,
            'duration': duration
        })
        
        cached_results = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_results:
            return cached_results

        results = tf_api.scrape_search(query=query, page_number=page, uploaded_when=uploaded_when, duration=duration)

        set_cache(config.INFORMATION_CACHE, cache_key, results)
        return results
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get(
    "/video-info",
    summary="Scrape detailed video information from a Tnaflix video URL",
    description="Extracts detailed metadata from a Tnaflix video page, including title, thumbnail, video URLs with quality, likes, dislikes, badges, views, upload date, description, tags, and duration. Requires a valid API key.",
)
async def get_tnaflix_video_info(
    request: Request,
    video_url: str,
    tf_api: TnaflixApi = Depends(get_tnaflix_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Retrieve detailed video information from a Tnaflix video URL.

    This endpoint scrapes metadata from a specified Tnaflix video page. The response includes comprehensive video details
    such as title, thumbnail, video URLs for different qualities, likes, dislikes, badges, views, upload date, description,
    tags, and duration.

    Args:
        request (Request): The incoming HTTP request.
        video_url (String): The request url containing the video URL.
        tf_api (TnaflixApi): The TNAFlix API dependency for scraping.

    Returns:
        Dict[str, Union[str, List[str], Dict[str, str]]]: A dictionary containing video details with the following keys:
            - title: Video title.
            - url: The input video URL.
            - thumbnail_placeholder: URL of the thumbnail image.
            - video_urls: Dictionary of video URLs with quality (e.g., '1080', '720').
            - likes: Number of likes.
            - dislikes: Number of dislikes.
            - badges: List of video badges/categories.
            - views: Number of views.
            - video_date: Upload date.
            - description: Video description.
            - tags: List of tags.
            - duration: Video duration in MM:SS format.

    Raises:
        HTTPException: 
            - 400: If the provided URL is invalid or not a Tnaflix video URL.
            - 500: If an error occurs during scraping or if no video information is extracted.
    """
    # Validate that the URL is from tnaflix.com
    if "tnaflix.com" not in str(video_url):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid URL. The URL must be a valid Tnaflix video URL."
        )

    try:
        cache_key = generate_cache_key({
            "route": "/tnaflix/video-info",
            "url": str(video_url)
        })

        cached_video_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_video_info:
            return cached_video_info

        video_info = tf_api.scrape_video_info(str(video_url))

        if not video_info:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="No video information could be extracted from the provided URL."
            )

        set_cache(config.INFORMATION_CACHE, cache_key, video_info)
        return video_info

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))