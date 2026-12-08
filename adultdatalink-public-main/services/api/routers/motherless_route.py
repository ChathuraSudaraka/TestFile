from core import config
from functions import *
from database import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/motherless",
    tags=["motherless"],
    responses={404: {"description": "Not found"}}
)

class MediaItem(BaseModel):
    media_type: str
    url: str
    title: str
    thumbnail: str
    gif_url: str
    duration: str
    views: int
    uploader: str
    video_count: int
    image_count: int
    extra_thumbnails: List[str]

class Comment(BaseModel):
    username: str
    avatar: str
    text: str
    timestamp: str

class Quickie(BaseModel):
    title: str
    url: str
    thumbnail: str

class RelatedVideo(BaseModel):
    title: str
    url: str
    thumbnail: str
    duration: str
    views: int

class RelatedGallery(BaseModel):
    title: str
    url: str
    thumbnail: str
    uploads: str
    video_count: int
    image_count: int
    extra_thumbnails: List[str]

class GalleryItem(BaseModel):
    title: str
    url: str
    thumbnail: str
    uploads: str
    video_count: int
    image_count: int
    extra_thumbnails: List[str]

class GalleryDetail(BaseModel):
    title: str
    url: str
    avatar: str
    views: int
    favorites: int
    uploads: int
    uploader: str
    uploader_url: str
    images: List[Dict[str, Union[str, int]]]
    videos: List[Dict[str, Union[str, int]]]
    comments: List[Comment]

class ImageItem(BaseModel):
    title: str
    url: str
    thumbnail: str
    views: int
    uploader: str
    uploader_url: str

class ImageDetail(BaseModel):
    title: str
    url: str
    image_url: str
    views: int
    uploader: str
    uploader_url: str
    uploader_subscribers: int
    tags: List[str]
    comments: List[Comment]
    quickies: List[Quickie]
    related_videos: List[RelatedVideo]
    related_galleries: List[RelatedGallery]
    related_groups: List[RelatedGallery]

class VideoItem(BaseModel):
    video_urls: Dict[str, str]
    title: str
    poster_image: str
    views: int
    poster: str
    poster_url: str
    poster_subscribers: int
    tags: List[str]
    comments: List[Comment]
    quickies: List[Quickie]
    related_videos: List[RelatedVideo]
    related_galleries: List[RelatedGallery]
    related_groups: List[RelatedGallery]

def get_motherless_api() -> MotherlessApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return MotherlessApi(proxies=proxy, headers=config.HEADERS)


@router.get(
    "/search",
    response_model=List[MediaItem],
    summary="Retrieve media search results from Motherless",
    description=(
        "Fetches a list of media items (videos, images, or galleries) from Motherless based on the specified search query and filters. "
        "Supports filtering by media type, sorting, and pagination. Responses are cached to improve performance for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with a list of media items",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "media_type": "video",
                            "url": "https://motherless.com/0000387",
                            "title": "Two stunning chicks going down on one another",
                            "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/0000387-small.jpg",
                            "gif_url": "https://cdn5-static.motherlessmedia.com/images/plc.gif",
                            "duration": "27:53",
                            "views": 229800,
                            "uploader": "L_I_L_I_T_H",
                            "video_count": 0,
                            "image_count": 0,
                            "extra_thumbnails": []
                        },
                        {
                            "media_type": "gallery",
                            "url": "https://motherless.com/G0015F33",
                            "title": "Cock cum tribute to huge boobs sult by Thukkamj",
                            "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/07A1CDE-zoom.png",
                            "gif_url": "https://cdn5-static.motherlessmedia.com/images/plc.gif",
                            "duration": "N/A",
                            "views": 0,
                            "uploader": "N/A",
                            "video_count": 0,
                            "image_count": 51,
                            "extra_thumbnails": [
                                "https://cdn5-thumbs.motherlessmedia.com/thumbs/61FB497-zoom.jpg",
                                "https://cdn5-thumbs.motherlessmedia.com/thumbs/4418981-zoom.jpg"
                            ]
                        }
                    ]
                }
            }
        },
        400: {
            "description": "Invalid search query or parameters provided",
            "content": {
                "application/json": {"example": {"detail": "Search query not specified"}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch search data"}}
            }
        }
    }
)
async def get_motherless_search(
    request: Request,
    search_query: str = Query(
        default="",
        description="The search term to query Motherless (e.g., 'boobs').",
        example="boobs"
    ),
    media_type: str = Query(
        default="",
        description="The type of media to search for ('videos', 'images', 'galleries'). Leave empty for all types.",
        example="videos"
    ),
    sort: str = Query(
        default="relevance",
        description="Sorting option for results (e.g., 'relevance', 'views', 'rating', 'date').",
        example="relevance"
    ),
    range: str = Query(
        default="0",
        description="Time range filter for results (e.g., '0' for all time).",
        example="0"
    ),
    size: str = Query(
        default="0",
        description="Size filter for results (e.g., '0' for all sizes).",
        example="0"
    ),
    page: int = Query(
        default=1,
        description="The page number to scrape (1 for the first page).",
        example=1,
        ge=1
    ),
    motherless_api: MotherlessApi = Depends(get_motherless_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[List[MediaItem], Dict]:
    """
    Retrieve media search results from Motherless.

    This endpoint fetches a list of media items (videos, images, or galleries) from Motherless based on the specified search query
    and optional filters. The response includes metadata for each item, such as media type, URL, title, thumbnail, GIF URL (for videos),
    duration (for videos), view count, uploader, and gallery-specific fields (video count, image count, extra thumbnails).
    The data is cached to optimize performance for subsequent requests with the same parameters.

    Args:
        request (Request): The incoming HTTP request object.
        search_query (str): The search term to query Motherless (e.g., 'boobs').
        media_type (str): The type of media to search for ('videos', 'images', 'galleries'). Defaults to all types if empty.
        sort (str): Sorting option for results (e.g., 'relevance', 'views', 'rating', 'date'). Defaults to 'relevance'.
        range (str): Time range filter for results (e.g., '0' for all time). Defaults to '0'.
        size (str): Size filter for results (e.g., '0' for all sizes). Defaults to '0'.
        page (int): The page number to scrape (1 for the first page). Must be positive.
        motherless_api (MotherlessApi): Dependency providing the Motherless API client for scraping.

    Returns:
        List[MediaItem]: A list of media item metadata objects with the following fields:
            - media_type (str): Type of media ('video', 'image', 'gallery').
            - url (str): The URL to the media item or gallery.
            - title (str): The title of the media item or gallery.
            - thumbnail (str): URL to the primary thumbnail image.
            - gif_url (str): URL to the GIF placeholder (if applicable, typically for videos).
            - duration (str): Duration of the video (e.g., '27:53') or 'N/A' for images/galleries.
            - views (int): Number of views for the media item.
            - uploader (str): Username of the uploader.
            - video_count (int): Number of videos in a gallery (0 for videos/images).
            - image_count (int): Number of images in a gallery (0 for videos/images).
            - extra_thumbnails (List[str]): List of additional thumbnail URLs for galleries.

    Raises:
        HTTPException:
            - 400: If the search query is empty or invalid parameters are provided.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        if not search_query:
            raise HTTPException(status_code=400, detail="Search query not specified")

        # Validate media_type
        valid_media_types = ["videos", "images", "galleries", ""]
        if media_type not in valid_media_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid media type. Must be one of {valid_media_types}"
            )

        # Construct parameters for caching and URL construction
        params = {
            'route': '/motherless/search',
            'search_query': search_query,
            'media_type': media_type,
            'sort': sort,
            'range': range,
            'size': size,
            'page': page
        }

        # Clean up parameters by removing None values
        params = {k: v for k, v in params.items() if v is not None}

        # Generate cache key based on cleaned-up parameters
        cache_key = generate_cache_key(params)

        # Check cache for existing results
        cached_posts = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_posts:
            return cached_posts

        posts = motherless_api.scrape_search(search_query, params)

        # Cache the results
        set_cache(config.INFORMATION_CACHE, cache_key, posts)
        return posts

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch search data: {str(exc)}")

@router.get(
    "/video",
    response_model=VideoItem,
    summary="Retrieve detailed information about a video",
    description=(
        "Fetches comprehensive metadata for a video from Motherless using either a video ID or URL. "
        "Includes details such as video URLs (multiple resolutions), title, poster image (thumbnail), views, "
        "uploader (poster), uploader profile URL, uploader subscribers, tags, comments, quickies, related media "
        "(videos, galleries, and groups). Responses are cached to improve performance for repeated requests. URLs containing "
    ),
    responses={
        200: {
            "description": "Successful response with video metadata",
            "content": {
                "application/json": {
                    "example": {
                        "video_urls": {
                            "480p": "https://cdn5-videos.motherlessmedia.com/videos/0023E70.mp4?...",
                            "720p": "https://cdn5-videos.motherlessmedia.com/videos/0023E70-720p.mp4?..."
                        },
                        "title": "Cute Teen Girl Blowjob And Cum In Mouth POV",
                        "poster_image": "https://cdn5-thumbs.motherlessmedia.com/thumbs/0023E70-small-7.jpg",
                        "views": 79217,
                        "poster": "Teutates",
                        "poster_url": "https://motherless.com/m/Teutates",
                        "poster_subscribers": 1733,
                        "tags": ["blowjob", "oral", "cum", "Cumshot", "teen", "pov"],
                        "comments": [
                            {
                                "username": "Boneman7200",
                                "avatar": "https://cdn5-avatars.motherlessmedia.com/thumbs/Boneman7200-small-avatar.jpg?t=62893a",
                                "text": "Insanely cute. Not the best cock sucker.",
                                "timestamp": "3h ago"
                            }
                        ],
                        "quickies": [
                            {
                                "title": "Orgasm time for seductive brunette",
                                "url": "https://motherless.com/017E960",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/017E960.jpg"
                            }
                        ],
                        "related_videos": [
                            {
                                "title": "Sister Squirts On Mirror While Brother Records",
                                "url": "https://motherless.com/2ED69E9",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/2ED69E9-small.jpg",
                                "duration": "01:18",
                                "views": 278900
                            }
                        ],
                        "related_galleries": [
                            {
                                "title": "Eyes",
                                "url": "https://motherless.com/G041C41A",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/AB73B65-small.jpg",
                                "uploads": "162 Videos / 634 Images",
                                "video_count": 162,
                                "image_count": 634,
                                "extra_thumbnails": [
                                    "https://cdn5-thumbs.motherlessmedia.com/thumbs/0697C82-zoom.jpg",
                                    "https://cdn5-thumbs.motherlessmedia.com/thumbs/D101796-zoom.jpg"
                                ]
                            }
                        ],
                        "related_groups": [
                            {
                                "title": "◙ Sweets II Revival",
                                "url": "https://motherless.com/g/____sweets_ii_revival",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/456D4F4-zoom.jpg",
                                "uploads": "151.9K Uploads",
                                "video_count": 0,
                                "image_count": 0,
                                "extra_thumbnails": []
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid video ID or URL provided",
            "content": {
                "application/json": {"example": {"detail": "No video ID or URL provided"}}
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
async def get_motherless_video(
    request: Request,
    video_id: str = Query(
        ...,
        description=(
            "The video identifier. Can be either a video ID (e.g., '0023E70') or a full URL "
            "(e.g., 'https://motherless.com/0023E70')."
        ),
        example="0023E70"
    ),
    motherless_api: MotherlessApi = Depends(get_motherless_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieve detailed metadata for a Motherless video.

    This endpoint fetches information about a specific video using the provided video ID or URL.
    The response includes comprehensive metadata such as video URLs (multiple resolutions), title,
    poster image (thumbnail), view count, uploader (poster) details, uploader subscribers, tags,
    comments, quickies, and related media (videos and galleries). The data is cached to optimize
    performance for subsequent requests with the same video ID. URLs containing 'nudevista.com' or
    'efukt.com' are excluded from the response.

    Args:
        request (Request): The incoming HTTP request object.
        video_id (str): The video ID or full URL of the video page.
        motherless_api (MotherlessApi): Dependency providing the Motherless API client for scraping.

    Returns:
        Dict: A dictionary containing the video metadata with the following keys:
            - video_urls (Dict[str, str]): Dictionary mapping resolution (e.g., '720p') to video URLs.
            - title (str): The title of the video.
            - poster_image (str): URL to the video's thumbnail image.
            - views (int): Number of views.
            - poster (str): Username of the uploader.
            - poster_url (str): URL to the uploader's profile.
            - poster_subscribers (int): Number of subscribers to the uploader.
            - tags (List[str]): List of tags associated with the video.
            - comments (List[Dict]): List of comments with username, avatar, text, and timestamp.
            - quickies (List[Dict]): List of quickies with title, URL, and thumbnail.
            - related_videos (List[Dict]): List of related videos with title, URL, thumbnail, duration, and views.
            - related_galleries (List[Dict]): List of related galleries with title, URL, thumbnail, and uploads.

    Raises:
        HTTPException:
            - 400: If the video ID or URL is invalid or missing.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        if not video_id:
            raise HTTPException(status_code=400, detail="No video ID or URL provided")

        # Generate cache key based on route and video_id
        cache_key = generate_cache_key({
            'route': '/motherless/video',
            'video_id': video_id
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch video information using the Motherless API
        response = motherless_api.scrape_video(video_id=video_id)

        if not response:
            raise HTTPException(status_code=500, detail="Failed to fetch video data")

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch video page: {str(exc)}")


@router.get(
    "/galleries",
    response_model=List[GalleryItem],
    summary="Retrieve galleries by type",
    description=(
        "Fetches a list of galleries from Motherless based on the specified type and page. "
        "Supported gallery types include 'normal', 'recent', 'created', 'viewed', 'favorited', and 'commented'. "
        "Responses are cached to improve performance for repeated requests. URLs containing 'nudevista.com' or 'efukt.com' are excluded."
    ),
    responses={
        200: {
            "description": "Successful response with gallery metadata",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "title": "Part of a Classic Series",
                            "url": "https://motherless.com/G6947167",
                            "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/68A47B8-zoom.jpg",
                            "uploads": "0 Videos / 3 Images",
                            "video_count": 0,
                            "image_count": 3,
                            "extra_thumbnails": [
                                "https://cdn5-thumbs.motherlessmedia.com/thumbs/6A6CE8E-zoom.jpg",
                                "https://cdn5-thumbs.motherlessmedia.com/thumbs/68A47B8-zoom.jpg"
                            ]
                        }
                    ]
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch galleries"}}
            }
        }
    }
)
async def get_motherless_galleries(
    request: Request,
    gallery_type: str = Query(
        default="normal",
        description="The type of galleries to fetch ('normal', 'recent', 'created', 'viewed', 'favorited', 'commented')",
        example="commented"
    ),
    page: int = Query(
        default=1,
        description="The page number for pagination",
        example=1,
        ge=1
    ),
    motherless_api: MotherlessApi = Depends(get_motherless_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> List[Dict]:
    """
    Retrieve a list of galleries from Motherless.

    This endpoint fetches galleries based on the specified type and page number. Supported types include
    'normal', 'recent', 'created', 'viewed', 'favorited', and 'commented'. The response includes gallery metadata
    such as title, URL, thumbnail, video and image counts, and extra thumbnails. Data is cached to optimize
    performance for subsequent requests. URLs containing 'nudevista.com' or 'efukt.com' are excluded.

    Args:
        request (Request): The incoming HTTP request object.
        gallery_type (str): The type of galleries to fetch (default: 'normal').
        page (int): The page number for pagination (default: 1).
        motherless_api (MotherlessApi): Dependency providing the Motherless API client for scraping.

    Returns:
        List[Dict]: A list of dictionaries containing gallery metadata with the following keys:
            - title (str): The title of the gallery.
            - url (str): The URL of the gallery.
            - thumbnail (str): The main thumbnail URL.
            - uploads (str): A string indicating the number of videos and images (e.g., '0 Videos / 3 Images').
            - video_count (int): Number of videos in the gallery.
            - image_count (int): Number of images in the gallery.
            - extra_thumbnails (List[str]): List of additional thumbnail URLs.

    Raises:
        HTTPException:
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Generate cache key based on route, gallery_type, and page
        cache_key = generate_cache_key({
            'route': '/motherless/galleries',
            'gallery_type': gallery_type,
            'page': page
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch gallery information using the Motherless API
        response = motherless_api.scrape_galleries(gallery_type=gallery_type, page=page)

        if not response:
            raise HTTPException(status_code=500, detail="Failed to fetch galleries")

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch galleries: {str(exc)}")

@router.get(
    "/gallery",
    response_model=GalleryDetail,
    summary="Retrieve detailed information about a gallery",
    description=(
        "Fetches comprehensive metadata for a specific gallery from Motherless using either a gallery ID or URL. "
        "Includes details such as title, avatar, views, favorites, uploads, uploader, uploader profile URL, images, videos, and comments. "
        "Responses are cached to improve performance for repeated requests. URLs containing 'nudevista.com' or 'efukt.com' are excluded."
    ),
    responses={
        200: {
            "description": "Successful response with gallery metadata",
            "content": {
                "application/json": {
                    "example": {
                        "title": "Part of a Classic Series",
                        "url": "https://motherless.com/G6947167",
                        "avatar": "https://cdn5-thumbs.motherlessmedia.com/thumbs/68A47B8-zoom.jpg",
                        "views": 49880,
                        "favorites": 250,
                        "uploads": 3,
                        "uploader": "defbite",
                        "uploader_url": "https://motherless.com/m/defbite",
                        "images": [
                            {
                                "title": "Making Mom and Dad Proud",
                                "url": "https://motherless.com/G6947167/6A6CD8C",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/6A6CD8C.jpg",
                                "views": 6900,
                                "uploader": "defbite"
                            }
                        ],
                        "videos": [
                            {
                                "title": "Car wash creep",
                                "url": "https://motherless.com/G0D7BF1B/FB24FA4",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/FB24FA4-small-7.jpg",
                                "duration": "00:36",
                                "views": 13000,
                                "uploader": "ftownforlife"
                            }
                        ],
                        "comments": [
                            {
                                "username": "stag6988",
                                "avatar": "https://cdn5-avatars.motherlessmedia.com/thumbs/stag6988-small-avatar.jpg?t=8e30a6",
                                "text": "OMG, she is beautiful and what a body....",
                                "timestamp": "03 Aug 2009"
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid gallery ID or URL provided",
            "content": {
                "application/json": {"example": {"detail": "No gallery ID or URL provided"}}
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
async def get_motherless_gallery(
    request: Request,
    gallery_id: str = Query(
        ...,
        description=(
            "The gallery identifier. Can be either a gallery ID (e.g., 'G6947167') or a full URL "
            "(e.g., 'https://motherless.com/G6947167')."
        ),
        example="G6947167"
    ),
    motherless_api: MotherlessApi = Depends(get_motherless_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    """
    Retrieve detailed metadata for a Motherless gallery.

    This endpoint fetches information about a specific gallery using the provided gallery ID or URL.
    The response includes comprehensive metadata such as title, avatar, view count, favorites, uploads,
    uploader details, images, and comments. The data is cached to optimize performance for subsequent
    requests. URLs containing 'nudevista.com' or 'efukt.com' are excluded.

    Args:
        request (Request): The incoming HTTP request object.
        gallery_id (str): The gallery ID or full URL of the gallery page.
        motherless_api (MotherlessApi): Dependency providing the Motherless API client for scraping.

    Returns:
        Dict: A dictionary containing the gallery metadata with the following keys:
            - title (str): The title of the gallery.
            - url (str): The URL of the gallery.
            - avatar (str): The gallery avatar image URL.
            - views (int): Number of views.
            - favorites (int): Number of favorites.
            - uploads (int): Number of uploads (images/videos).
            - uploader (str): Username of the uploader.
            - uploader_url (str): URL to the uploader's profile.
            - images (List[Dict]): List of images with title, URL, thumbnail, views, and uploader.
            - comments (List[Dict]): List of comments with username, avatar, text, and timestamp.

    Raises:
        HTTPException:
            - 400: If the gallery ID or URL is invalid or missing.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        if not gallery_id:
            raise HTTPException(status_code=400, detail="No gallery ID or URL provided")

        # Generate cache key based on route and gallery_id
        cache_key = generate_cache_key({
            'route': '/motherless/gallery',
            'gallery_id': gallery_id
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch gallery information using the Motherless API
        response = motherless_api.scrape_gallery_details(gallery_id=gallery_id)

        if not response:
            raise HTTPException(status_code=500, detail="Failed to fetch gallery data")

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch gallery page: {str(exc)}")

@router.get(
    "/images",
    response_model=List[ImageItem],
    summary="Retrieve images by type",
    description=(
        "Fetches a list of images from Motherless based on the specified type and page. "
        "Supported image types include 'default', 'recent', 'live', 'favorited', 'viewed', 'commented', 'popular', and 'archives'. "
        "Responses are cached to improve performance for repeated requests. URLs containing 'nudevista.com' or 'efukt.com' are excluded."
    ),
    responses={
        200: {
            "description": "Successful response with image metadata",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "title": "Captions",
                            "url": "https://motherless.com/C0FAB83",
                            "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/C0FAB83.jpg",
                            "views": 0,
                            "uploader": "rico516",
                            "uploader_url": "https://motherless.com/m/rico516"
                        }
                    ]
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch images"}}
            }
        }
    }
)
async def get_motherless_images(
    request: Request,
    image_type: str = Query(
        default="default",
        description="The type of images to fetch ('default', 'recent', 'live', 'favorited', 'viewed', 'commented', 'popular', 'archives')",
        example="recent"
    ),
    page: int = Query(
        default=1,
        description="The page number for pagination",
        example=1,
        ge=1
    ),
    motherless_api: MotherlessApi = Depends(get_motherless_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> List[Dict]:
    """
    Retrieve a list of images from Motherless.

    This endpoint fetches images based on the specified type and page number. Supported types include
    'default', 'recent', 'live', 'favorited', 'viewed', 'commented', 'popular', and 'archives'. The response includes
    image metadata such as title, URL, thumbnail, views, uploader, and uploader URL. Data is cached to optimize
    performance for subsequent requests. URLs containing 'nudevista.com' or 'efukt.com' are excluded.

    Args:
        request (Request): The incoming HTTP request object.
        image_type (str): The type of images to fetch (default: 'default').
        page (int): The page number for pagination (default: 1).
        motherless_api (MotherlessApi): Dependency providing the Motherless API client for scraping.

    Returns:
        List[Dict]: A list of dictionaries containing image metadata with the following keys:
            - title (str): The title of the image.
            - url (str): The URL of the image.
            - thumbnail (str): The thumbnail URL.
            - views (int): Number of views.
            - uploader (str): Username of the uploader.
            - uploader_url (str): URL to the uploader's profile.

    Raises:
        HTTPException:
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Generate cache key based on route, image_type, and page
        cache_key = generate_cache_key({
            'route': '/motherless/images',
            'image_type': image_type,
            'page': page
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch image information using the Motherless API
        response = motherless_api.scrape_images(image_type=image_type, page=page)

        if not response:
            raise HTTPException(status_code=500, detail="Failed to fetch images")

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch images: {str(exc)}")

@router.get(
    "/image",
    response_model=ImageDetail,
    summary="Retrieve detailed information about an image",
    description=(
        "Fetches comprehensive metadata for a specific image from Motherless using either an image ID or URL. "
        "Includes details such as title, image URL, views, uploader, uploader profile URL, uploader subscribers, tags, comments, "
        "quickies, related videos, galleries, and groups. Responses are cached to improve performance for repeated requests. "
        "URLs containing 'nudevista.com' or 'efukt.com' are excluded."
    ),
    responses={
        200: {
            "description": "Successful response with image metadata",
            "content": {
                "application/json": {
                    "example": {
                        "title": "Captions",
                        "url": "https://motherless.com/C0FAB83",
                        "image_url": "https://cdn5-images.motherlessmedia.com/images/9F88329.jpg",
                        "views": 0,
                        "uploader": "rico516",
                        "uploader_url": "https://motherless.com/m/rico516",
                        "uploader_subscribers": 100,
                        "tags": ["captions", "funny"],
                        "comments": [
                            {
                                "username": "user123",
                                "avatar": "https://cdn5-avatars.motherlessmedia.com/thumbs/user123-small-avatar.jpg",
                                "text": "Great caption!",
                                "timestamp": "01 Jan 2025"
                            }
                        ],
                        "quickies": [
                            {
                                "title": "Another funny image",
                                "url": "https://motherless.com/017E960",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/017E960.jpg"
                            }
                        ],
                        "related_videos": [
                            {
                                "title": "Related Video",
                                "url": "https://motherless.com/2ED69E9",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/2ED69E9-small.jpg",
                                "duration": "01:18",
                                "views": 278900
                            }
                        ],
                        "related_galleries": [
                            {
                                "title": "Eyes",
                                "url": "https://motherless.com/G041C41A",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/AB73B65-small.jpg",
                                "uploads": "162 Videos / 634 Images",
                                "video_count": 162,
                                "image_count": 634,
                                "extra_thumbnails": [
                                    "https://cdn5-thumbs.motherlessmedia.com/thumbs/0697C82-zoom.jpg"
                                ]
                            }
                        ],
                        "related_groups": [
                            {
                                "title": "Sweets II Revival",
                                "url": "https://motherless.com/g/____sweets_ii_revival",
                                "thumbnail": "https://cdn5-thumbs.motherlessmedia.com/thumbs/456D4F4-zoom.jpg",
                                "uploads": "151.9K Uploads",
                                "video_count": 0,
                                "image_count": 0,
                                "extra_thumbnails": []
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid image ID or URL provided",
            "content": {
                "application/json": {"example": {"detail": "No image ID or URL provided"}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch image page"}}
            }
        }
    }
)
async def get_motherless_image(
    request: Request,
    image_id: str = Query(
        ...,
        description=(
            "The image identifier. Can be either an image ID (e.g., 'C0FAB83') or a full URL "
            "(e.g., 'https://motherless.com/C0FAB83')."
        ),
        example="C0FAB83"
    ),
    motherless_api: MotherlessApi = Depends(get_motherless_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    """
    Retrieve detailed metadata for a Motherless image.

    This endpoint fetches information about a specific image using the provided image ID or URL.
    The response includes comprehensive metadata such as title, image URL, views, uploader details, tags, comments,
    quickies, related videos, galleries, and groups. The data is cached to optimize performance for subsequent
    requests. URLs containing 'nudevista.com' or 'efukt.com' are excluded.

    Args:
        request (Request): The incoming HTTP request object.
        image_id (str): The image ID or full URL of the image page.
        motherless_api (MotherlessApi): Dependency providing the Motherless API client for scraping.

    Returns:
        Dict: A dictionary containing the image metadata with the following keys:
            - title (str): The title of the image.
            - url (str): The URL of the image page.
            - image_url (str): The URL of the full-size image.
            - views (int): Number of views.
            - uploader (str): Username of the uploader.
            - uploader_url (str): URL to the uploader's profile.
            - uploader_subscribers (int): Number of uploader subscribers.
            - tags (List[str]): List of tags associated with the image.
            - comments (List[Dict]): List of comments with username, avatar, text, and timestamp.
            - quickies (List[Dict]): List of quickie media with title, URL, and thumbnail.
            - related_videos (List[Dict]): List of related videos with title, URL, thumbnail, duration, and views.
            - related_galleries (List[Dict]): List of related galleries with title, URL, thumbnail, uploads, video/image counts, and extra thumbnails.
            - related_groups (List[Dict]): List of related groups with title, URL, thumbnail, uploads, and empty counts.

    Raises:
        HTTPException:
            - 400: If the image ID or URL is invalid or missing.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        if not image_id:
            raise HTTPException(status_code=400, detail="No image ID or URL provided")

        # Generate cache key based on route and image_id
        cache_key = generate_cache_key({
            'route': '/motherless/image',
            'image_id': image_id
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch image information using the Motherless API
        response = motherless_api.scrape_image_details(image_id=image_id)

        if not response:
            raise HTTPException(status_code=500, detail="Failed to fetch image data")

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch image page: {str(exc)}")