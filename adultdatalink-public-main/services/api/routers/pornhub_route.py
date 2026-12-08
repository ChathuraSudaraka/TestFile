from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/pornhub",
    tags=["pornhub"],
    responses={404: {"description": "Not found"}}
)



def get_pornhub_api() -> PornhubApiClass:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    headers = {
        **config.HEADERS, 
        "Origin": "https://pornhub.com",
        "Referer": "https://pornhub.com",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    return PornhubApiClass(proxies=proxy, headers=headers)


@router.get("/get-video-by-id")
async def get_video_by_id(
    request: Request,
    video_id: str = Query(..., description="The unique identifier of the video (e.g., 'ph560b93077ddae')"),
    ph_api: PornhubApiClass = Depends(get_pornhub_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    """
    Retrieve detailed information about a specific video by its ID.

    This endpoint fetches comprehensive details for a video specified by its unique video ID.
    Returns a JSON object containing video information or null if the video is not found.

    Args:
        video_id (str): The unique identifier of the video (required). Typically in the format 'phxxxxxxxxxxxxxx'

    Returns:
        Dict: JSON response containing:
            - video: Object with video details or null if not found, containing:
                - title: Video title
                - duration: Length in MM:SS format
                - views: Number of views
                - video_id: Unique video identifier
                - rating: Rating percentage
                - ratings: Number of ratings
                - url: Video URL
                - default_thumb: Default thumbnail URL
                - thumb: Primary thumbnail URL
                - publish_date: ISO format publication date (e.g., "2015-10-05T10:30:08")
                - segment: Video segment (e.g., 'straight')
                - thumbs: List of thumbnail objects (size, width, height, src)
                - tags: List of tag names
                - categories: List of category names
                - pornstars: List of pornstar names

    Raises:
        HTTPException: 400 if the video_id is invalid or empty
        HTTPException: 500 if there's an internal server error

    Example:
        GET /get-video-by-id?video_id=ph560b93077ddae
    """
    try:
        response = ph_api.get_video_by_id(video_id)
        return response
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get("/search")
async def search(
    request: Request,
    q: str = Query(..., description="Search query string (required)"),
    page: Optional[int] = Query(None, description="Page number for pagination (e.g., 1, 2, 3)"),
    ordering: Optional[str] = Query(
        None,
        description="Sort order of results",
        enum=["featured", "newest", "mostviewed", "rating"]
    ),
    thumbsize: Optional[str] = Query(
        None,
        description="Size of thumbnail images",
        enum=["small", "medium", "large", "small_hd", "medium_hd", "large_hd"]
    ),
    category: Optional[str] = Query(None, description="Filter by specific category"),
    phrase: Optional[List[str]] = Query(
        None,
        description="List of pornstar names to filter by (e.g., ['Star Name'])"
    ),
    tags: Optional[List[str]] = Query(
        None,
        description="List of tags to filter by (e.g., ['tag1', 'tag2'])"
    ),
    period: Optional[str] = Query(
        None,
        description="Time period for ordered results (only works with ordering)",
        enum=["weekly", "monthly", "alltime"]
    ),
    ph_api: PornhubApiClass = Depends(get_pornhub_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    """
    Search for videos with various filtering options.

    This endpoint allows searching for videos using multiple parameters to filter and sort results.
    Returns a JSON object containing an array of video objects under the 'videos' key.

    Args:
        q (str): The search term to look for (required)
        page (int, optional): Page number for paginated results
        ordering (str, optional): How to sort the results. Options:
            - 'featured': Featured videos
            - 'newest': Most recent videos
            - 'mostviewed': Most viewed videos
            - 'rating': Highest rated videos
        thumbsize (str, optional): Size of returned thumbnails. Options:
            - 'small': Small size
            - 'medium': Medium size
            - 'large': Large size
            - 'small_hd': Small HD
            - 'medium_hd': Medium HD
            - 'large_hd': Large HD
        category (str, optional): Filter by specific category
        phrase (List[str], optional): Filter by specific pornstars
        tags (List[str], optional): Filter by specific tags
        period (str, optional): Time period for ordered results. Options:
            - 'weekly': Last week
            - 'monthly': Last month
            - 'alltime': All time

    Returns:
        Dict: JSON response containing:
            - videos: List of video objects, each containing:
                - title: Video title
                - duration: Length in MM:SS format
                - views: Number of views
                - video_id: Unique video identifier
                - rating: Rating percentage
                - ratings: Number of ratings
                - url: Video URL
                - default_thumb: Default thumbnail URL
                - thumb: Primary thumbnail URL
                - publish_date: ISO format publication date
                - segment: Video segment
                - thumbs: List of thumbnail objects (size, width, height, src)
                - tags: List of tag names
                - categories: List of category names
                - pornstars: List of pornstar names

    Raises:
        HTTPException: 400 if invalid parameter values are provided
        HTTPException: 500 if there's an internal server error

    Example:
        GET /search?q=test&ordering=mostviewed&period=weekly&tags=["tag1"]
    """
    try:
        response = ph_api.search(
            q=q,
            page=page,
            ordering=ordering,
            thumbsize=thumbsize,
            category=category,
            phrase=phrase,
            tags=tags,
            period=period
        )
        return response
    except ValueError as ve:
        # Handle validation errors from the search function
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get("/pornstars")
async def get_pornstars_scraped(
    request: Request,
    ordering: Optional[str] = Query(
        "trending",
        description="Sort order",
        enum=["trending", "most_viewed", "most_subscribed", "alphabetical", "num_videos", "random"]
    ),
    performer_type: Optional[str] = Query(None, enum=["amateur", "pornstar"]),
    gender: Optional[str] = Query("all", enum=["all", "male", "female", "trans_woman", "trans_man"]),
    piercings: Optional[str] = Query("all", enum=["all", "yes", "no"]),
    ethnicity: Optional[str] = Query("all", enum=["all", "asian", "black", "indian", "latin", "middle_eastern", "mixed", "white", "other"]),
    hair_color: Optional[str] = Query("all", enum=["all", "auburn", "bald", "black", "blonde", "brunette", "grey", "red", "various", "other"]),
    tattoos: Optional[str] = Query("all", enum=["all", "yes", "no"]),
    breast_type: Optional[str] = Query("all", enum=["all", "natural", "fake"]),
    cup_size: Optional[str] = Query("all", enum=["all", "a", "b", "c", "d", "e", "f_z"]),
    page: Optional[int] = Query(1, ge=1),
    ph_api: PornhubApiClass = Depends(get_pornhub_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        result = ph_api.get_pornstars(
            ordering=ordering,
            performer_type=performer_type,
            gender=gender,
            piercings=piercings,
            ethnicity=ethnicity,
            hair_color=hair_color,
            tattoos=tattoos,
            breast_type=breast_type,
            cup_size=cup_size,
            page=page
        )
        return result
    except Exception as exc:
        application_logger().error(f"Pornstars scrape error: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to scrape pornstars")

@router.get(
    "/pornstar-information",
    response_model=Dict,
    summary="Retrieve detailed information about a Pornhub pornstar or model",
    description=(
        "Fetches comprehensive profile metadata for a Pornhub pornstar or model using their name. "
        "Automatically handles redirects between `/model/` and `/pornstar/` slugs. "
        "Includes name, avatar, cover image, ranks, stats (views, subscribers), bio, about text, "
        "social links, detailed info (measurements, height, gender, etc.), verification status, "
        "and award badges. Responses are cached for performance."
    ),
    responses={
        200: {
            "description": "Successful response with full profile metadata",
            "content": {
                "application/json": {
                    "example": {
                        "name": "ANGELA WHITE",
                        "url": "https://www.pornhub.com/pornstar/angela-white",
                        "type": "pornstar",
                        "avatar": "https://ei.phncdn.com/(m=ewILGCjadOf)...a083f228-1fda-4802-9115-0540861f5f24.jpg",
                        "cover": "https://ei.phncdn.com/pics/users/...1323x270.jpg",
                        "ranks": {
                            "model_rank": "6",
                            "weekly_rank": "N/A",
                            "monthly_rank": "6",
                            "last_month": "6",
                            "yearly_rank": "7"
                        },
                        "stats": {
                            "video_views": 1695254964,
                            "subscribers": 1169009,
                            "profile_views": 239305482
                        },
                        "bio": "Although she now resides in California, this busty stunner from down under...",
                        "about": "ONLYFANS.COM/ANGELAWHITE",
                        "social_links": [
                            {
                                "platform": "official",
                                "url": "https://onlyfans.com/angelawhite?c=2"
                            },
                            {
                                "platform": "twitter",
                                "url": "https://www.twitter.com/angelawhite"
                            },
                            {
                                "platform": "instagram",
                                "url": "https://www.instagram.com/theangelawhite"
                            }
                        ],
                        "details": {
                            "relationship_status": "Single",
                            "interested_in": "Guys and Girls",
                            "gender": "Female",
                            "birth_place": "Sydney, New South Wales, Australia",
                            "measurements": "40GG-28-38",
                            "height": "5 ft 3 in (160 cm)",
                            "weight": "130 lbs (59 kg)",
                            "hair_color": "Brunette",
                            "eye_color": "Blue",
                            "fake_boobs": "No",
                            "tattoos": "Yes",
                            "piercings": "No"
                        },
                        "verified": True,
                        "award_winner": True
                    }
                }
            }
        },
        400: {
            "description": "Invalid name format",
            "content": {
                "application/json": {
                    "example": {"detail": "Name must contain at least one character"}
                }
            }
        },
        404: {
            "description": "Profile not found",
            "content": {
                "application/json [31m": {
                    "example": {"detail": "Profile not found"}
                }
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to fetch profile"}
                }
            }
        }
    }
)
async def get_pornhub_pornstar_information(
    request: Request,
    name: str = Query(
        ...,
        description="Name of the pornstar or model (e.g., 'angela white', 'crystal lust'). Spaces are converted to hyphens.",
        example="angela white"
    ),
    ph_api: PornhubApiClass = Depends(get_pornhub_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    """
    Retrieve full profile information for a Pornhub pornstar or model.

    This endpoint accepts a name (with spaces or hyphens), normalizes it, and searches both
    `/pornstar/` and `/model/` endpoints. It follows redirects automatically and extracts
    rich metadata including images, stats, bio, social links, and detailed attributes.

    The response is cached using a hash of the route and normalized name to improve
    performance on repeated requests.

    Args:
        request (Request): The incoming HTTP request object.
        name (str): The name of the performer. Spaces are converted to hyphens (e.g., 'angela white' → 'angela-white').
        ph_api (PornhubApiClass): Dependency injecting the Pornhub scraper with proxy and headers.

    Returns:
        Dict: A dictionary containing complete profile data with the following structure:
            - name (str): Display name
            - url (str): Canonical profile URL
            - type (str): 'pornstar' or 'model'
            - avatar (str): Profile picture URL
            - cover (str): Header cover image URL
            - ranks (Dict[str, str]): Model rank, weekly, monthly, yearly, etc.
            - stats (Dict[str, int]): video_views, subscribers, profile_views
            - bio (str): Full biography (pornstar only)
            - about (str): Short "About" blurb
            - social_links (List[Dict]): Platform and URL
            - details (Dict[str, str]): Measurements, height, gender, etc.
            - verified (bool): Has verified badge
            - award_winner (bool): Has trophy badge

    Raises:
        HTTPException:
            - 400: If name is empty or invalid
            - 404: If no profile is found on either /pornstar/ or /model/
            - 500: If scraping fails or timeout occurs
    """
    try:
        # Input validation
        if not name or not name.strip():
            raise HTTPException(status_code=400, detail="Name is required")

        # Normalize name: strip, lowercase, replace spaces with hyphens
        normalized_name = name.strip().lower()
        if " " in normalized_name:
            normalized_name = normalized_name.replace(" ", "-")

        # Generate cache key
        cache_key = generate_cache_key({
            'route': '/pornhub/pornstar-information',
            'name': normalized_name
        })

        # Check cache
        cached_profile = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_profile:
            return cached_profile

        # Fetch profile
        result = ph_api.get_profile(normalized_name)

        # Handle not found
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])

        # Cache and return
        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result

    except HTTPException:
        # Re-raise known HTTP errors
        raise
    except Exception as exc:
        # Log unexpected errors
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail="Failed to fetch profile")

@router.get(
    "/video-information",
    summary="Full video media information (qualities, HLS/MP4 URLs, VR, thumbnails, …)",
    description=(
        "Accepts any Pornhub video URL, embed URL or just the `viewkey`. "
        "Extracts the viewkey, fetches official metadata, and scrapes the embed page "
        "for complete media routes, thumbnails, VR flag, etc."
    ),
    responses={
        200: {"description": "Complete video information"},
        400: {"description": "Invalid URL / missing viewkey"},
        404: {"description": "Video not found"},
        500: {"description": "Server error"},
    },
)
async def video_information(
    request: Request,
    video_url: str = Query(
        ...,
        description="Full video URL, embed URL or just the viewkey",
        example="https://www.pornhub.com/view_video.php?viewkey=68f8f357d4dcb",
    ),
    ph_api: PornhubApiClass = Depends(get_pornhub_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key),
) -> Dict:
    # Extract viewkey (supports raw key, full URL, or embed URL)
    viewkey = ph_api._extract_viewkey(video_url)
    if not viewkey:
        raise HTTPException(status_code=400, detail="Could not extract viewkey from the supplied URL")

    # Get official metadata
    basic_resp = ph_api.get_video_by_id(viewkey)
    if "error" in basic_resp or not basic_resp.get("video"):
        raise HTTPException(status_code=404, detail="Video not found (official API)")
    basic = basic_resp["video"]

    # Scrape full media JSON from embed page
    media = ph_api._scrape_player_json(viewkey)
    if "error" in media:
        application_logger().log(f"Media scrape failed for viewkey {viewkey}: {media['error']}", severity="error")
        media = {}  # Still return basic data

    # Return full payload
    return {"basic": basic, "media": media}