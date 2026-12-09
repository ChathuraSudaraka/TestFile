from core import config
from functions import *
from database import *
from dependencies import verify_api_key, application_logger




router = APIRouter(
    prefix="/erome",
    tags=["erome"],
    responses={404: {"description": "Not found"}}
)

def get_erome_api() -> EromeApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return EromeApi(proxies=proxy, headers=config.HEADERS)


class Comment(BaseModel):
    username: Optional[str]
    text: Optional[str]

class MorePost(BaseModel):
    album_link: Optional[str]
    title: Optional[str]
    username: Optional[str]
    thumbnail: Optional[str]
    video_count: Optional[int]

class Album(BaseModel):
    title: Optional[str]
    user: Optional[str]
    user_avatar: Optional[str]
    views: Optional[int]
    likes: Optional[int]
    reposts: Optional[int]
    comments: List[Comment]
    video_sources: List[str]
    image_sources: List[str] = []
    more_posts: List[MorePost]

class HomeAlbum(BaseModel):
    album_link: Optional[str]
    title: Optional[str]
    thumbnail: Optional[str]
    user: Optional[str]
    user_avatar: Optional[str]
    views: Optional[int]
    video_amount: Optional[int]
    likes: Optional[int]

class SearchAlbum(BaseModel):
    album_link: Optional[str]
    title: Optional[str]
    thumbnail: Optional[str]
    user: Optional[str]
    user_avatar: Optional[str]
    views: Optional[int]
    video_amount: Optional[int]
    image_amount: Optional[int]

class UserPost(BaseModel):
    album_link: Optional[str]
    title: Optional[str]
    thumbnail: Optional[str]
    views: Optional[int]
    video_count: Optional[int]
    image_count: Optional[int]

class UserProfile(BaseModel):
    username: Optional[str]
    avatar: Optional[str]
    post_count: Optional[int]
    view_count: Optional[int]
    follower_count: Optional[int]
    bio: Optional[str]
    posts: List[UserPost]

@router.get(
    "/home",
    response_model=List[HomeAlbum],
    summary="Retrieve album metadata from Erome homepage",
    description=(
        "Fetches a list of albums from the Erome homepage based on the specified feed type and page number. "
        "Includes metadata such as album link, title, thumbnail, user, user avatar, views, and video count. "
        "Responses are cached to improve performance for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with a list of album metadata",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "album_link": "/a/example-album",
                            "title": "Example Album",
                            "thumbnail": "https://s.erome.com/example.jpg",
                            "user": "example_user",
                            "user_avatar": "https://s.erome.com/avatar.jpg",
                            "views": 12345,
                            "video_amount": 5,
                            "likes": "null"
                        }
                    ]
                }
            }
        },
        400: {
            "description": "Invalid feed type or page number provided",
            "content": {
                "application/json": {"example": {"message": "Invalid feed type", "code": 400}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch homepage data"}}
            }
        }
    }
)
async def get_erome_home(
    request: Request,
    feed_type: str = Query(
        default="hot",
        description="The type of feed to scrape (e.g., 'hot', 'new'). Defaults to 'hot'.",
        example="hot"
    ),
    page_number: int = Query(
        default=0,
        description="The page number to scrape (0 for the first page).",
        example=0,
        ge=0
    ),
    erome_api: EromeApi = Depends(get_erome_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[List[HomeAlbum], Dict]:
    """
    Retrieve album metadata from the Erome homepage.

    This endpoint fetches a list of albums from the Erome homepage based on the specified feed type
    and page number. The response includes metadata for each album, such as the album link, title,
    thumbnail, user, user avatar, view count, and video count. The data is cached to optimize
    performance for subsequent requests with the same parameters.

    Args:
        request (Request): The incoming HTTP request object.
        feed_type (str): The type of feed to scrape (e.g., 'hot', 'new'). Defaults to 'hot'.
        page_number (int): The page number to scrape (0 for the first page). Must be non-negative.
        erome_api (EromeApi): Dependency providing the Erome API client for scraping.

    Returns:
        List[HomeAlbum]: A list of album metadata objects with the following fields:
            - album_link (str): The relative URL to the album.
            - title (str): The title of the album.
            - thumbnail (str): URL to the album's thumbnail image.
            - user (str): The username of the album's creator.
            - user_avatar (str): URL to the user's avatar image.
            - views (int): Number of views for the album.
            - video_amount (int): Number of videos in the album.
            - likes (int, optional): Number of likes (currently not available, set to null).

    Raises:
        HTTPException:
            - 400: If the feed type is invalid or page number is negative.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Validate feed_type
        valid_feed_types = ["hot", "new"]  # Add other valid feed types if applicable
        if feed_type not in valid_feed_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid feed type. Must be one of {valid_feed_types}"
            )

        # Generate cache key based on route, feed_type, and page_number
        cache_key = generate_cache_key({
            'route': '/erome/home',
            'feed_type': feed_type,
            'page_number': page_number
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch album information using the Erome API
        response = erome_api.scrape_home(feed_type=feed_type, page_number=page_number)

        # Check for API errors
        if isinstance(response, dict) and 'api_error' in response:
            raise HTTPException(
                status_code=response.get('code', 500),
                detail=response['api_error']
            )

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch homepage data: {str(exc)}")


@router.get(
    "/album",
    response_model=Album,
    summary="Retrieve detailed metadata from an Erome album",
    description=(
        "Fetches detailed metadata for a specific Erome album using the album ID. "
        "Includes title, user, user avatar, views, likes, reposts, comments (username and text), "
        "video source URLs, and more posts (album link, title, username, thumbnail, video count). "
        "Responses are cached to improve performance for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with album metadata",
            "content": {
                "application/json": {
                    "example": {
                        "title": "cutie pie",
                        "user": "Deeejayyy",
                        "user_avatar": "https://avatar.erome.com/54x54/2046/q2eYimNy.jpeg",
                        "views": 7200,
                        "likes": 45,
                        "reposts": 4,
                        "comments": [
                            {"username": "ErikGarca193179", "text": "Que rico"},
                            {"username": "asdfsadsad", "text": "name?"}
                        ],
                        "video_sources": ["https://v109.erome.com/4784/1Yym14jI/yoZHt7m9_720p.mp4"],
                        "more_posts": [
                            {
                                "album_link": "/a/dliN0ZQf",
                                "title": "she is obsessed with his dick",
                                "username": "Deeejayyy",
                                "thumbnail": "https://s61.erome.com/4784/dliN0ZQf/thumbs/sWeq9ECs.jpg",
                                "video_count": 1
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid album ID provided",
            "content": {
                "application/json": {"example": {"message": "Invalid album ID", "code": 400}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch album data"}}
            }
        }
    }
)
async def get_erome_album(
    request: Request,
    album_id: str = Query(
        default="https://www.erome.com/a/1Yym14jI",
        description="The ID of the album to scrape (e.g., '1Yym14jI') or the full url (e.g. 'https://www.erome.com/a/1Yym14jI')",
        example="https://www.erome.com/a/1Yym14jI"
    ),
    erome_api: EromeApi = Depends(get_erome_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, Dict]:
    """
    Retrieve detailed metadata for an Erome album.

    This endpoint fetches metadata for a specific Erome album using the provided album ID.
    The response includes the album's title, user, user avatar, views, likes, reposts, comments,
    video source URLs, and related posts. The data is cached to optimize performance for
    subsequent requests with the same album ID.

    Args:
        request (Request): The incoming HTTP request object.
        album_id (str): The ID of the album to scrape or the full url with https:// scheme
        erome_api (EromeApi): Dependency providing the Erome API client for scraping.

    Returns:
        Dict: A dictionary containing album metadata with the following keys:
            - title (str): The title of the album.
            - user (str): The username of the album's creator.
            - user_avatar (str): URL to the user's avatar image.
            - views (int): Number of views for the album.
            - likes (int): Number of likes for the album.
            - reposts (int): Number of reposts for the album.
            - comments (List[Dict]): List of comments with username and text.
            - video_sources (List[str]): List of video source MP4 URLs.
            - more_posts (List[Dict]): List of related posts with album link, title, username, thumbnail, and video count.

    Raises:
        HTTPException:
            - 400: If the album ID is invalid.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Validate album_id (basic check for non-empty and alphanumeric)
        # if not album_id or not re.match(r'^[a-zA-Z0-9]+$', album_id):
        #     raise HTTPException(
        #         status_code=400,
        #         detail="Invalid album ID"
        #     )

        # Generate cache key based on route and album_id
        cache_key = generate_cache_key({
            'route': '/erome/album',
            'album_id': album_id
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch album information using the Erome API
        response = erome_api.scrape_album(album_id=album_id)

        # Check for API errors
        if isinstance(response, dict) and 'api_error' in response:
            raise HTTPException(
                status_code=response.get('code', 500),
                detail=response['api_error']
            )

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch album data: {str(exc)}")


@router.get(
    "/search",
    response_model=List[SearchAlbum],
    summary="Retrieve album metadata from Erome search results",
    description=(
        "Fetches a list of albums from Erome search results based on the specified query, order, and page number. "
        "Includes metadata such as album link, title, thumbnail, user, user avatar, views, video count, and image count. "
        "Responses are cached to improve performance for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with a list of album metadata",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "album_link": "/a/6UwwN3Xw",
                            "title": "Plays with boobs on camera, tits in video chat",
                            "thumbnail": "https://s48.erome.com/4787/6UwwN3Xw/thumbs/ECiREFhF.jpeg",
                            "user": "AnnaCarolina",
                            "user_avatar": "https://avatar.erome.com/36x36/1797/AHEzwca4.jpeg",
                            "views": 59,
                            "video_amount": 1,
                            "image_amount": 1
                        }
                    ]
                }
            }
        },
        400: {
            "description": "Invalid query, order, or page number provided",
            "content": {
                "application/json": {"example": {"message": "Invalid order type", "code": 400}}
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
async def get_erome_search(
    request: Request,
    query: str = Query(
        ...,
        description="The search query to scrape (e.g., 'boobs').",
        example="boobs"
    ),
    order: str = Query(
        default="hot",
        description="The order of results ('hot' or 'new'). Defaults to 'hot'.",
        example="hot"
    ),
    page_number: int = Query(
        default=0,
        description="The page number to scrape (0 for the first page).",
        example=0,
        ge=0
    ),
    erome_api: EromeApi = Depends(get_erome_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[List[SearchAlbum], Dict]:
    """
    Retrieve album metadata from Erome search results.

    This endpoint fetches a list of albums from Erome search results based on the specified query,
    order, and page number. The response includes metadata for each album, such as the album link,
    title, thumbnail, user, user avatar, view count, video count, and image count. The data is cached
    to optimize performance for subsequent requests with the same parameters.

    Args:
        request (Request): The incoming HTTP request object.
        query (str): The search query to scrape (e.g., 'boobs').
        order (str): The order of results ('hot' or 'new'). Defaults to 'hot'.
        page_number (int): The page number to scrape (0 for the first page). Must be non-negative.
        erome_api (EromeApi): Dependency providing the Erome API client for scraping.

    Returns:
        List[SearchAlbum]: A list of album metadata objects with the following fields:
            - album_link (str): The relative URL to the album.
            - title (str): The title of the album.
            - thumbnail (str): URL to the album's thumbnail image.
            - user (str): The username of the album's creator.
            - user_avatar (str): URL to the user's avatar image or default avatar text.
            - views (int): Number of views for the album.
            - video_amount (int): Number of videos in the album.
            - image_amount (int): Number of images in the album.

    Raises:
        HTTPException:
            - 400: If the query is empty, order is invalid, or page number is negative.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Validate query
        if not query.strip():
            raise HTTPException(
                status_code=400,
                detail="Search query cannot be empty"
            )

        # Validate order
        valid_orders = ["hot", "new"]
        if order not in valid_orders:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid order type. Must be one of {valid_orders}"
            )

        # Generate cache key based on route, query, order, and page_number
        cache_key = generate_cache_key({
            'route': '/erome/search',
            'query': query,
            'order': order,
            'page_number': page_number
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch album information using the Erome API
        response = erome_api.scrape_search(query=query, order=order, page_number=page_number)

        # Check for API errors
        if isinstance(response, dict) and 'api_error' in response:
            raise HTTPException(
                status_code=response.get('code', 500),
                detail=response['api_error']
            )

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch search data: {str(exc)}")

@router.get(
    "/user",
    response_model=UserProfile,
    summary="Retrieve user profile metadata from Erome",
    description=(
        "Fetches metadata for a specific Erome user profile, including username, avatar, post count, "
        "view count, follower count, bio, and a list of posts. Supports pagination for posts via the "
        "max_pages parameter. Responses are cached to improve performance for repeated requests."
    ),
    responses={
        200: {
            "description": "Successful response with user profile metadata",
            "content": {
                "application/json": {
                    "example": {
                        "username": "baddie_leaker",
                        "avatar": "https://avatar.erome.com/2135/M3TmHkq8.jpeg",
                        "post_count": 523,
                        "view_count": 13500000,
                        "follower_count": 7049,
                        "bio": "Only the best leaks\nLatina baddies",
                        "posts": [
                            {
                                "album_link": "/a/xjWUyUVL",
                                "title": "Teen Latina fucks dildo exposed",
                                "thumbnail": "https://s57.erome.com/4792/xjWUyUVL/thumbs/QEnWLIU4.jpeg",
                                "views": 430,
                                "video_count": 1,
                                "image_count": 3
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid username or max_pages provided",
            "content": {
                "application/json": {"example": {"message": "Invalid username", "code": 400}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"detail": "Failed to fetch user data"}}
            }
        }
    }
)
async def get_erome_user(
    request: Request,
    username: str = Query(
        ...,
        description="The username or full URL of the user to scrape (e.g., 'baddie_leaker' or 'https://www.erome.com/baddie_leaker').",
        example="baddie_leaker"
    ),
    max_pages: int = Query(
        default=1,
        description="Maximum number of pages to scrape for posts (1 or higher).",
        example=1,
        ge=1
    ),
    erome_api: EromeApi = Depends(get_erome_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[UserProfile, Dict]:
    """
    Retrieve metadata for an Erome user profile.

    This endpoint fetches metadata for a specific Erome user profile using the provided username or URL.
    The response includes the username, avatar, post count, view count, follower count, bio, and a list of posts.
    The posts can be paginated using the max_pages parameter. The data is cached to optimize performance for
    subsequent requests with the same parameters.

    Args:
        request (Request): The incoming HTTP request object.
        username (str): The username or full URL of the user to scrape.
        max_pages (int): Maximum number of pages to scrape for posts (must be 1 or higher). Defaults to 1.
        erome_api (EromeApi): Dependency providing the Erome API client for scraping.

    Returns:
        UserProfile: A dictionary containing user profile metadata with the following fields:
            - username (str): The username of the user.
            - avatar (str): URL to the user's avatar image.
            - post_count (int): Number of posts by the user.
            - view_count (int): Total views across all posts.
            - follower_count (int): Number of followers.
            - bio (str): The user's bio/description.
            - posts (List[Dict]): List of posts with album link, title, thumbnail, views, video count, and image count.

    Raises:
        HTTPException:
            - 400: If the username is empty or max_pages is invalid.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Validate username
        if not username.strip():
            raise HTTPException(
                status_code=400,
                detail="Username cannot be empty"
            )

        # Validate max_pages
        if max_pages < 1:
            raise HTTPException(
                status_code=400,
                detail="max_pages must be 1 or higher"
            )

        # Generate cache key based on route, username, and max_pages
        cache_key = generate_cache_key({
            'route': '/erome/user',
            'username': username,
            'max_pages': max_pages
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch user information using the Erome API
        response = erome_api.scrape_user(username=username, max_pages=max_pages)

        # Check for API errors
        if isinstance(response, dict) and 'api_error' in response:
            raise HTTPException(
                status_code=response.get('code', 500),
                detail=response['api_error']
            )

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to fetch user data: {str(exc)}")