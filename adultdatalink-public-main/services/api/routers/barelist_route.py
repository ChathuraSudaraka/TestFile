from core import config
from functions import *
from dependencies import verify_api_key, application_logger



router = APIRouter(
    prefix="/barelist",
    tags=["barelist"],
    responses={404: {"description": "Not found"}}
)


def get_barelist_api() -> BarelistApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return BarelistApi(proxies=proxy, headers=config.HEADERS)


@router.get("/feed")
async def feed(
    request: Request,
    bl_api: BarelistApi = Depends(get_barelist_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/barelist/feed'
        })
        
        cached_feed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_feed:
            return cached_feed

        posts = bl_api.scrape_feed()

        set_cache(config.INFORMATION_CACHE, cache_key, posts)
        return posts
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get(
    "/video-information",
    response_model=Dict,
    summary="Retrieve detailed information about a Barelist video",
    description=(
        "Fetches metadata for a video from Barelist using either a video ID or URL. "
        "Includes details such as the model's name, profile picture, Barelist rank, career status, "
        "country, height, hair color, bust size, video title, and raw MP4 video URL."
    ),
    responses={
        200: {
            "description": "Successful response with video and model metadata",
            "content": {
                "application/json": {
                    "example": {
                        "name": "Florane Russell",
                        "profile_picture": "https://banner.barelist.com/images/models/Florane_Russell.jpg",
                        "rank": "#4268",
                        "career": "Pornstar",
                        "country": "Czech Republic",
                        "height": "168 cm / 5'6\"",
                        "hair_color": "Blonde",
                        "bust_size": "34D",
                        "video_title": "Four Black Studs for Blonde Nympho Featuring Florane Russell",
                        "raw_video_mp4_url": "https://img01.barelist.com/videos/tgp/four-black-studs-for-blonde-nympho-ft-florane-russell-12052018/four-black-studs-for-blonde-nympho-ft-florane-russell-12052018-blp.mp4",
                        "video_id": "37739",
                        "url": "https://www.barelist.com/video_37739_tgp/four-black-studs-for-blonde-nympho-ft-florane-russell-12052018.html"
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
                "application/json": {"example": {"message": "Failed to fetch video page", "code": 500}}
            }
        }
    }
)
async def get_barelist_video_information(
    request: Request,
    video_id: str = Query(
        ...,
        description=(
            "The video identifier. Can be either a video ID (e.g., '37739') or a full URL "
            "(e.g., 'https://www.barelist.com/video_37739_tgp/...')."
        ),
        example="37739"
    ),
    bl_api: BarelistApi = Depends(get_barelist_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieve detailed metadata for a Barelist video.

    This endpoint fetches information about a specific video using the provided video ID or URL.
    The response includes metadata such as the model's name, profile picture, Barelist rank, 
    career status, country, height, hair color, bust size, video title, and raw MP4 video URL.
    The data is cached to optimize performance for subsequent requests with the same video ID.

    Args:
        request (Request): The incoming HTTP request object.
        video_id (str): The video ID or full URL of the video page.
        barelist_api (BarelistApi): Dependency providing the Barelist API client for scraping.

    Returns:
        Dict: A dictionary containing the video and model metadata with the following keys:
            - name (str): Model's name.
            - profile_picture (str): URL to the model's profile image.
            - rank (str): Barelist rank of the model.
            - career (str): Model's career status (e.g., 'Pornstar').
            - country (str): Model's country of origin.
            - height (str): Model's height.
            - hair_color (str): Model's hair color.
            - bust_size (str): Model's bust size.
            - video_title (str): Title of the video.
            - raw_video_mp4_url (str): URL to the raw MP4 video file.
            - video_id (str): The video ID.
            - url (str): The canonical URL of the video page.

    Raises:
        HTTPException: 
            - 400: If the video ID or URL is invalid or missing.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        # Generate cache key based on route and video_id
        cache_key = generate_cache_key({
            'route': '/barelist/video-information',
            'video_id': video_id
        })

        # Check for cached response
        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        # Fetch video information using the Barelist API
        response = bl_api.get_video_information(video_id=video_id)

        # Check for error response
        if "message" in response and "code" in response:
            raise HTTPException(status_code=response["code"], detail=response["message"])

        # Cache the response
        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        # Log the error with request context
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to retrieve video information: {str(exc)}")

@router.get(
    "/search",
    response_model=List[Dict],
    summary="Search Barelist for models, scenes, pictures, or videos",
    description=(
        "Searches Barelist for models, galleries, pictures, or videos based on a query string. "
        "Supports filtering by search type (all, models, galleries, pictures, videos). "
        "Returns metadata including model details (name, alias, galleries, rank, match percentage, thumbnail) "
        "and scene details (title, URL, thumbnail, associated model)."
    ),
    responses={
        200: {
            "description": "Successful response with search results",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "type": "model",
                            "name": "Abella Danger",
                            "alias": "None",
                            "total_galleries": "123",
                            "rank": "#12",
                            "match_percentage": "95% Match",
                            "model_url": "https://www.barelist.com/models/id_1234_abella-danger.html",
                            "thumbnail": "https://banner.barelist.com/images/models/Abella_Danger.jpg"
                        },
                        {
                            "type": "video",
                            "title": "Abella Danger in Action",
                            "scene_url": "https://www.barelist.com/video_12345_tgp/abella-danger-in-action.html",
                            "thumbnail": "https://img01.barelist.com/videos/tgp/abella-danger-in-action/abella-danger-in-action-blp.jpg",
                            "model": "Abella Danger",
                            "model_url": "https://www.barelist.com/models/id_1234_abella-danger.html"
                        }
                    ]
                }
            }
        },
        400: {
            "description": "Invalid query or search type provided",
            "content": {
                "application/json": {"example": {"message": "No query provided", "code": 400}}
            }
        },
        500: {
            "description": "Server error during search",
            "content": {
                "application/json": {"example": {"message": "Failed to perform search", "code": 500}}
            }
        }
    }
)
async def search_barelist(
    request: Request,
    query: str = Query(
        ...,
        description="The search term (e.g., 'Abella Danger').",
        example="Abella Danger"
    ),
    search_type: str = Query(
        "all",
        description="Type of search: 'all', 'models', 'galleries', 'pictures', or 'videos'.",
        enum=["all", "models", "galleries", "pictures", "videos"]
    ),
    bl_api: BarelistApi = Depends(get_barelist_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> List[Dict]:
    """
    Search Barelist for models, scenes, pictures, or videos.

    This endpoint searches Barelist using the provided query string and optional search type.
    The response includes metadata for models (name, alias, total galleries, rank, match percentage, thumbnail)
    and scenes (title, URL, thumbnail, associated model). Results are cached to optimize performance.

    Args:
        request (Request): The incoming HTTP request object.
        query (str): The search term (e.g., 'Abella Danger').
        search_type (str): Type of search ('all', 'models', 'galleries', 'pictures', 'videos'). Default is 'all'.
        bl_api (BarelistApi): Dependency providing the Barelist API client for scraping.

    Returns:
        List[Dict]: A list of dictionaries containing search results with the following possible keys:
            - For models:
                - type (str): 'model'
                - name (str): Model's name
                - alias (str): Model's alias or 'None'
                - total_galleries (str): Number of galleries
                - rank (str): Barelist rank
                - match_percentage (str): Match percentage
                - model_url (str): URL to model page
                - thumbnail (str): URL to model thumbnail
            - For scenes (pictures/videos):
                - type (str): 'picture' or 'video'
                - title (str): Scene title
                - scene_url (str): URL to scene page
                - thumbnail (str): URL to scene thumbnail
                - model (str): Associated model's name
                - model_url (str): URL to associated model's page

    Raises:
        HTTPException:
            - 400: If the query is empty or invalid.
            - 500: If an error occurs during search or processing.
    """
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="No query provided")

        cache_key = generate_cache_key({
            'route': '/barelist/search',
            'query': query,
            'search_type': search_type
        })

        cached_results = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_results:
            return cached_results

        results = bl_api.search_barelist(query=query, search_type=search_type)

        set_cache(config.INFORMATION_CACHE, cache_key, results)
        return results

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to perform search: {str(exc)}")


@router.get(
    "/pornstar-information",
    response_model=Dict,
    summary="Retrieve detailed information about a Barelist pornstar",
    description=(
        "Fetches comprehensive metadata for a pornstar from Barelist using either a model ID or URL. "
        "Includes personal details, social media posts, galleries, visitor comments, and suggested models."
    ),
    responses={
        200: {
            "description": "Successful response with pornstar metadata",
            "content": {
                "application/json": {
                    "example": {
                        "name": "Abella Danger",
                        "alias": "Bella Danger",
                        "profile_picture": "https://banner.barelist.com/images/models/Abella_Danger.jpg",
                        "rank": "#194",
                        "career": "Pornstar",
                        "ethnicity": "Caucasian",
                        "country": "United States",
                        "birthday": "November 19, 1995",
                        "hair_color": "Brown",
                        "height": "162 cm / 5'3\"",
                        "weight": "59 kg / 129 lb",
                        "bust_size": "32C",
                        "total_links": "225",
                        "added_date": "02/02/2015",
                        "biography": "Abella Danger was born in the United States on November 19, 1995, and is also known as Bella Danger...",
                        "social_posts": [
                            {
                                "text": "i wanna give a grapefruit blowjob!!!!!",
                                "timestamp": "7/29/2019 1:45:03 AM",
                                "media_url": "N/A"
                            }
                        ],
                        "galleries": [
                            {
                                "title": "Nikki Benz screws Abella Danger and her boyfriend",
                                "url": "https://www.barelist.com/pictures/...",
                                "type": "picture",
                                "likes": "N/A"
                            }
                        ],
                        "comments": [
                            {
                                "author": "example_user",
                                "timestamp": "12/17/2015 10:21:13 AM",
                                "text": "Abella is one extremely beautiful and very talented young lady..."
                            }
                        ],
                        "suggested_models": [
                            {
                                "name": "Anna De Ville",
                                "url": "https://www.barelist.com/models/id_12345_Anna_De_Ville.html"
                            }
                        ],
                        "url": "https://www.barelist.com/models/id_13513_Abella_Danger.html"
                    }
                }
            }
        },
        400: {
            "description": "Invalid model ID or URL provided",
            "content": {
                "application/json": {"example": {"message": "No model ID or URL provided", "code": 400}}
            }
        },
        500: {
            "description": "Server error during data retrieval",
            "content": {
                "application/json": {"example": {"message": "Failed to fetch model page", "code": 500}}
            }
        }
    }
)
async def get_pornstar_information(
    request: Request,
    model_id: str = Query(
        ...,
        description=(
            "The model identifier. Can be either a model ID (e.g., '13513') or a full URL "
            "(e.g., 'https://www.barelist.com/models/id_13513_Abella_Danger.html')."
        ),
        example="13513"
    ),
    bl_api: BarelistApi = Depends(get_barelist_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieve detailed metadata for a Barelist pornstar.

    This endpoint fetches comprehensive information about a pornstar using the provided model ID or URL.
    The response includes personal details (name, alias, rank, career, ethnicity, country, birthday, 
    hair color, height, weight, bust size, total links, added date, biography), social media posts, 
    galleries, visitor comments, and suggested models. The data is cached to optimize performance.

    Args:
        request (Request): The incoming HTTP request object.
        model_id (str): The model ID or full URL of the model page.
        bl_api (BarelistApi): Dependency providing the Barelist API client for scraping.

    Returns:
        Dict: A dictionary containing the pornstar metadata with the following keys:
            - name (str): Model's name.
            - alias (str): Model's nickname or 'None'.
            - profile_picture (str): URL to profile image.
            - rank (str): Barelist rank.
            - career (str): Career status.
            - ethnicity (str): Ethnicity.
            - country (str): Country of origin.
            - birthday (str): Birthday.
            - hair_color (str): Hair color.
            - height (str): Height.
            - weight (str): Weight.
            - bust_size (str): Bust size.
            - total_links (str): Total number of galleries.
            - added_date (str): Date added to Barelist.
            - biography (str): Biography text.
            - social_posts (List[Dict]): List of social media posts with text, timestamp, and optional media_url.
            - galleries (List[Dict]): List of galleries with title, url, type, and optional likes.
            - comments (List[Dict]): List of visitor comments with author, timestamp, and text.
            - suggested_models (List[Dict]): List of suggested models with name and url.
            - url (str): Canonical model page URL.

    Raises:
        HTTPException:
            - 400: If the model ID or URL is invalid or missing.
            - 500: If an error occurs during data retrieval or processing.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/barelist/pornstar-information',
            'model_id': model_id
        })

        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        response = bl_api.fetch_pornstar_information(model_id=model_id)

        if "message" in response and "code" in response:
            raise HTTPException(status_code=response["code"], detail=response["message"])

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except HTTPException as exc:
        raise exc
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to retrieve pornstar information: {str(exc)}")