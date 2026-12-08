from redgifs import MediaType, Order
from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/redgifs",
    tags=["redgifs"],
    responses={404: {"description": "Not found"}}
)



def get_redgifs_api():
    """Provides a new RedGifs API instance with a random proxy.

    Returns:
        RedGifsApi: Initialized API instance with proxy configuration.
    """
    proxy_info = get_random_proxy(config.PROXIES_FILE) or {}
    proxy = proxy_info.get('ip') or proxy_info.get('proxy')
    return RedGifsApi(proxy=proxy)

@router.get(
    "/feed",
    summary="Retrieve top weekly RedGifs content",
    description="""
    Retrieves the 'Top This Week' feed from RedGifs with optional filters for media type, count, and page.
    Returns a list of media metadata (GIFs or images) based on the specified parameters.

    **Parameters**:
    - **count**: Number of results to return (1-100). Defaults to 30.
    - **page**: Page number to retrieve (positive integer). Defaults to 1.
    - **media_type**: Media type to retrieve ('g' for GIFs, 'i' for images). Defaults to 'g'.

    **Returns**:
    - A dictionary containing the media type and a list of media metadata objects with details such as ID, title, URLs, and duration.

    **Raises**:
    - **HTTPException (422)**: If invalid parameters are provided.
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with feed results",
            "content": {
                "application/json": {
                    "example": {
                        "media_type": "g",
                        "items": [
                            {
                                "id": "abcxyz",
                                "title": "Sample GIF",
                                "urls": {"web_url": "https://redgifs.com/watch/abcxyz", "hd": "https://cdn.redgifs.com/abcxyz.mp4"},
                                "duration": 10.5
                            }
                        ]
                    }
                }
            }
        },
        422: {"description": "Invalid parameters", "content": {"application/json": {"example": {"detail": "Invalid media type"}}}},
        400: {"description": "Error retrieving feed", "content": {"application/json": {"example": {"detail": "Error retrieving feed"}}}}
    }
)
async def get_redgifs_feed(
    request: Request,
    count: int = Query(30, le=100, ge=1, description="Number of results to return (1-100)"),
    page: int = Query(1, ge=1, description="Page number to retrieve"),
    media_type: MediaType = Query(MediaType.GIF, description="Media type: 'g' for GIFs, 'i' for images"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        feeds = rg_api.get_feeds(count=count, page=page, media_type=media_type)
        items = feeds.gifs if media_type == MediaType.GIF else feeds.images
        return {
            'media_type': media_type.value,
            'items': [object_attributes_to_dict(item) for item in items]
        }
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving feed: {str(exc)}")

@router.get(
    "/trending",
    summary="Retrieve trending RedGifs content",
    description="""
    Retrieves trending content from RedGifs, such as tags, GIFs, or images, based on the specified parameter.

    **Parameters**:
    - **parameter**: Type of trending content ('tags', 'gif', or 'image'). Required.

    **Returns**:
    - A dictionary containing the parameter and a list of trending items (tags or media metadata).

    **Raises**:
    - **HTTPException (422)**: If the parameter is invalid or missing.
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with trending content",
            "content": {
                "application/json": {
                    "example": {
                        "parameter": "gif",
                        "items": [
                            {
                                "id": "abcxyz",
                                "title": "Trending GIF",
                                "urls": {"web_url": "https://redgifs.com/watch/abcxyz"}
                            }
                        ]
                    }
                }
            }
        },
        422: {"description": "Invalid parameter", "content": {"application/json": {"example": {"detail": "Invalid parameter: invalid. Valid options: tags, gif, image"}}}},
        400: {"description": "Error retrieving trending data", "content": {"application/json": {"example": {"detail": "Error retrieving trending data"}}}}
    }
)
async def get_redgifs_trending(
    request: Request,
    parameter: str = Query(..., description="Content type: 'tags', 'gif', or 'image'"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    valid_parameters = {'tags', 'gif', 'image'}
    try:
        parameter = parameter.strip().lower()
        if parameter not in valid_parameters:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid parameter: {parameter}. Valid options: {', '.join(valid_parameters)}"
            )
        if parameter == 'tags':
            items = rg_api.get_tags(trending=True)
        else:
            media = rg_api.get_media(trending=True, media_type=parameter)
            items = [object_attributes_to_dict(item) for item in media] if media else []
        return {
            'parameter': parameter,
            'items': items
        }
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving trending data: {str(exc)}")

@router.get(
    "/gif",
    summary="Retrieve a specific RedGifs GIF",
    description="""
    Retrieves details of a specific GIF by its ID.

    **Parameters**:
    - **gif_id**: Unique ID of the GIF (e.g., 'abcxyz' from 'https://redgifs.com/watch/abcxyz'). Required.

    **Returns**:
    - A dictionary containing the GIF's metadata, including ID, title, URLs, and duration.

    **Raises**:
    - **HTTPException (404)**: If the GIF is not found.
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with GIF details",
            "content": {
                "application/json": {
                    "example": {
                        "gif": {
                            "id": "abcxyz",
                            "title": "Sample GIF",
                            "urls": {"web_url": "https://redgifs.com/watch/abcxyz"},
                            "duration": 10.5
                        }
                    }
                }
            }
        },
        404: {"description": "GIF not found", "content": {"application/json": {"example": {"detail": "GIF not found"}}}},
        400: {"description": "Error retrieving GIF", "content": {"application/json": {"example": {"detail": "Error retrieving GIF"}}}}
    }
)
async def get_redgifs_gif(
    request: Request,
    gif_id: str = Query(..., description="RedGifs GIF ID"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        gif_data = rg_api.get_gif(gif_id)
        if not gif_data:
            raise HTTPException(status_code=404, detail="GIF not found")
        return {'gif': object_attributes_to_dict(gif_data)}
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving GIF: {str(exc)}")

@router.get(
    "/tags",
    summary="Retrieve RedGifs tags",
    description="""
    Retrieves a list of tags from RedGifs, either trending or all available tags.

    **Parameters**:
    - **trending**: If True, returns trending tags sorted by count; otherwise, all tags. Defaults to False.

    **Returns**:
    - A dictionary containing a list of tag objects with name and count.

    **Raises**:
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with tags",
            "content": {
                "application/json": {
                    "example": {
                        "items": [
                            {"name": "r/CaughtPublic", "count": 2034},
                            {"name": "Vintage", "count": 19051}
                        ]
                    }
                }
            }
        },
        400: {"description": "Error retrieving tags", "content": {"application/json": {"example": {"detail": "Error retrieving tags"}}}}
    }
)
async def get_redgifs_tags(
    request: Request,
    trending: bool = Query(False, description="Retrieve trending tags if True, all tags if False"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        try:
            tags_data = rg_api.get_tags(trending=trending)
        except Exception:
            if trending:
                tags_data = rg_api.get_tags(trending=False)
            else:
                raise
        raw_items = getattr(tags_data, 'tags', tags_data)
        if not isinstance(raw_items, (list, tuple)):
            raw_items = list(raw_items) if raw_items else []
        serialized = [
            t if isinstance(t, (str, dict)) else object_attributes_to_dict(t)
            for t in raw_items
        ]
        return {'items': serialized}
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        return {'items': []}

@router.get(
    "/creator",
    summary="Retrieve a RedGifs creator's profile",
    description="""
    Retrieves a RedGifs creator's profile and content by username, with optional filters for count, page, order, and media type.

    **Parameters**:
    - **username**: Creator's username. Required.
    - **count**: Number of results to return (1-100). Defaults to 10.
    - **page**: Page number to retrieve (positive integer). Defaults to 1.
    - **order**: Sorting order: 'TRENDING', 'TOP', 'LATEST', 'OLDEST', 'RECENT', 'BEST', 'TOP28', 'NEW'. Defaults to 'RECENT'.
    - **media_type**: Media type: 'g' for GIFs, 'i' for images. Defaults to 'g'.

    **Returns**:
    - A dictionary containing the creator's profile and content metadata.

    **Raises**:
    - **HTTPException (404)**: If the creator is not found.
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with creator details",
            "content": {
                "application/json": {
                    "example": {
                        "creator": {
                            "username": "example_user",
                            "gifs": [{"id": "abcxyz", "urls": {"web_url": "https://redgifs.com/watch/abcxyz"}}]
                        }
                    }
                }
            }
        },
        404: {"description": "Creator not found", "content": {"application/json": {"example": {"detail": "Creator not found"}}}},
        400: {"description": "Error retrieving creator", "content": {"application/json": {"example": {"detail": "Error retrieving creator"}}}}
    }
)
async def get_redgifs_creator(
    request: Request,
    username: str = Query(..., description="Creator's username"),
    count: int = Query(10, le=100, ge=1, description="Number of results to return (1-100)"),
    page: int = Query(1, ge=1, description="Page number to retrieve"),
    order: Order = Query(Order.RECENT, description="Order of results: TRENDING, TOP, LATEST, OLDEST, RECENT, BEST, TOP28, NEW"),
    media_type: MediaType = Query(MediaType.GIF, description="Media type: 'g' for GIFs, 'i' for images"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        creator_data = rg_api.get_creator(username, page, count, order, media_type)
        if not creator_data:
            raise HTTPException(status_code=404, detail="Creator not found")
        return {'creator': object_attributes_to_dict(creator_data)}
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving creator: {str(exc)}")

@router.get(
    "/search",
    summary="Search for RedGifs media",
    description="""
    Searches RedGifs for GIFs or images based on a query string, with optional filters for media type, count, page, and order.

    **Parameters**:
    - **media_type**: Media type to search ('gif' or 'image'). Required.
    - **search_text**: Search query text (e.g., 'funny'). Required.
    - **count**: Number of results to return (1-100). Defaults to 10.
    - **page**: Page number to retrieve (positive integer). Defaults to 1.
    - **order**: Sorting order: 'TRENDING', 'TOP', 'LATEST', 'OLDEST', 'RECENT', 'BEST', 'TOP28', 'NEW'. Defaults to 'TRENDING'.

    **Returns**:
    - A dictionary containing the search text, media type, and a list of media metadata.

    **Raises**:
    - **HTTPException (422)**: If media_type or search_text is invalid.
    - **HTTPException (500)**: If the API returns an error.
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with search results",
            "content": {
                "application/json": {
                    "example": {
                        "search_text": "funny",
                        "media_type": "gif",
                        "items": [
                            {
                                "id": "abcxyz",
                                "title": "Funny GIF",
                                "urls": {"web_url": "https://redgifs.com/watch/abcxyz"}
                            }
                        ]
                    }
                }
            }
        },
        422: {"description": "Invalid parameters", "content": {"application/json": {"example": {"detail": "Media type must be 'gif' or 'image'"}}}},
        500: {"description": "API error", "content": {"application/json": {"example": {"detail": "Invalid media_type or search_text"}}}},
        400: {"description": "Error retrieving search results", "content": {"application/json": {"example": {"detail": "Error retrieving search results"}}}}
    }
)
async def get_redgifs_search(
    request: Request,
    media_type: str = Query(..., description="Media type: 'gif' or 'image'"),
    search_text: str = Query(..., description="Search query text"),
    count: int = Query(10, le=100, ge=1, description="Number of results to return (1-100)"),
    page: int = Query(1, ge=1, description="Page number to retrieve"),
    order: Order = Query(Order.TRENDING, description="Order of results: TRENDING, TOP, LATEST, OLDEST, RECENT, BEST, TOP28, NEW"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        if media_type not in ['gif', 'image']:
            raise HTTPException(status_code=422, detail="Media type must be 'gif' or 'image'")
        media_results = rg_api.search_media(search_text, media_type, page, count, order)
        if isinstance(media_results, dict) and 'error' in media_results:
            raise HTTPException(status_code=500, detail=media_results['error'])
        return {
            'search_text': search_text,
            'media_type': media_type,
            'items': [object_attributes_to_dict(item) for item in (media_results.gifs if media_type == 'gif' else media_results.images)]
        }
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving search results: {str(exc)}")

@router.get(
    "/tag-suggestions",
    summary="Retrieve RedGifs tag suggestions",
    description="""
    Retrieves tag suggestions from RedGifs based on a query string.

    **Parameters**:
    - **query**: Tag query to generate suggestions (e.g., 'fun'). Required.

    **Returns**:
    - A dictionary containing a list of tag suggestion objects with name and count.

    **Raises**:
    - **HTTPException (422)**: If the query is missing.
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with tag suggestions",
            "content": {
                "application/json": {
                    "example": {
                        "items": [
                            {"name": "funny", "count": 5000},
                            {"name": "fun", "count": 3000}
                        ]
                    }
                }
            }
        },
        422: {"description": "Query not specified", "content": {"application/json": {"example": {"detail": "Query not specified"}}}},
        400: {"description": "Error retrieving tag suggestions", "content": {"application/json": {"example": {"detail": "Error retrieving tag suggestions"}}}}
    }
)
async def get_redgifs_tag_suggestions(
    request: Request,
    query: str = Query(..., description="Tag query to retrieve suggestions"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        if not query:
            raise HTTPException(status_code=422, detail="Query not specified")
        suggestions = rg_api.fetch_tag_suggestions(query)
        return suggestions
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving tag suggestions: {str(exc)}")

@router.get(
    "/creators",
    summary="Retrieve a list of RedGifs creators",
    description="""
    Retrieves a list of RedGifs creators with optional filters for page, count, order, verified status, and tags.

    **Parameters**:
    - **page**: Page number to retrieve (positive integer). Defaults to 1.
    - **count**: Number of results to return (1-100). Defaults to 10.
    - **order**: Sorting order: 'TRENDING', 'TOP', 'LATEST', 'OLDEST', 'RECENT', 'BEST', 'TOP28', 'NEW'. Defaults to 'RECENT'.
    - **verified**: If True, returns only verified creators. Defaults to False.
    - **tags**: Optional list of tags to filter creators by content.

    **Returns**:
    - A dictionary containing a list of creator metadata objects.

    **Raises**:
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with creator list",
            "content": {
                "application/json": {
                    "example": {
                        "items": [
                            {
                                "username": "example_user",
                                "verified": True,
                                "gifs": [{"id": "abcxyz", "urls": {"web_url": "https://redgifs.com/watch/abcxyz"}}]
                            }
                        ]
                    }
                }
            }
        },
        400: {"description": "Error retrieving creators", "content": {"application/json": {"example": {"detail": "Error retrieving creators"}}}}
    }
)
async def get_redgifs_creators(
    request: Request,
    page: int = Query(1, ge=1, description="Page number to retrieve"),
    count: int = Query(10, le=100, ge=1, description="Number of results to return (1-100)"),
    order: Order = Query(Order.RECENT, description="Order of results: TRENDING, TOP, LATEST, OLDEST, RECENT, BEST, TOP28, NEW"),
    verified: bool = Query(False, description="Filter for verified creators only"),
    tags: Optional[List[str]] = Query(None, description="List of tags to filter creators"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        creators = rg_api.search_creators(page=page, order=order, verified=verified, tags=tags)
        return {'items': [object_attributes_to_dict(item) for item in creators.creators]}
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving creators: {str(exc)}")

@router.get(
    "/web-urls",
    summary="Retrieve RedGifs GIF web URLs",
    description="""
    Retrieves web URLs for GIFs based on a search query, with optional filters for count, page, and order.

    **Parameters**:
    - **query**: Search query to retrieve GIF URLs (e.g., 'funny'). Required.
    - **count**: Number of results to return (1-100). Defaults to 10.
    - **page**: Page number to retrieve (positive integer). Defaults to 1.
    - **order**: Sorting order: 'TRENDING', 'TOP', 'LATEST', 'OLDEST', 'RECENT', 'BEST', 'TOP28', 'NEW'. Defaults to 'TRENDING'.

    **Returns**:
    - A dictionary containing a list of GIF web URLs.

    **Raises**:
    - **HTTPException (422)**: If the query is missing.
    - **HTTPException (400)**: If an error occurs during retrieval.
    """,
    responses={
        200: {
            "description": "Successful response with web URLs",
            "content": {
                "application/json": {
                    "example": {
                        "items": ["https://redgifs.com/watch/abcxyz", "https://redgifs.com/watch/def456"]
                    }
                }
            }
        },
        422: {"description": "Query not specified", "content": {"application/json": {"example": {"detail": "Query not specified"}}}},
        400: {"description": "Error retrieving web URLs", "content": {"application/json": {"example": {"detail": "Error retrieving web URLs"}}}}
    }
)
async def get_redgifs_web_urls(
    request: Request,
    query: str = Query(..., description="Search query to retrieve GIF web URLs"),
    count: int = Query(10, le=100, ge=1, description="Number of results to return (1-100)"),
    page: int = Query(1, ge=1, description="Page number to retrieve"),
    order: Order = Query(Order.TRENDING, description="Order of results: TRENDING, TOP, LATEST, OLDEST, RECENT, BEST, TOP28, NEW"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        if not query:
            raise HTTPException(status_code=422, detail="Query not specified")
        urls = rg_api.get_web_urls(query, order, count, page)
        return {'items': urls}
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving web URLs: {str(exc)}")

@router.get(
    "/embed-url",
    summary="Convert RedGifs web URL to embed URL",
    description="""
    Converts a RedGifs web URL to an embed URL for embedding content.

    **Parameters**:
    - **web_url**: RedGifs web URL (e.g., 'https://redgifs.com/watch/abcxyz'). Required.

    **Returns**:
    - A dictionary containing the embed URL.

    **Raises**:
    - **HTTPException (422)**: If the web URL is invalid or missing.
    - **HTTPException (400)**: If an error occurs during conversion.
    """,
    responses={
        200: {
            "description": "Successful response with embed URL",
            "content": {
                "application/json": {
                    "example": {"embed_url": "https://redgifs.com/ifr/abcxyz"}
                }
            }
        },
        422: {"description": "Invalid web URL", "content": {"application/json": {"example": {"detail": "Invalid web URL"}}}},
        400: {"description": "Error retrieving embed URL", "content": {"application/json": {"example": {"detail": "Error retrieving embed URL"}}}}
    }
)
async def get_redgifs_embed_url(
    request: Request,
    web_url: str = Query(..., description="RedGifs web URL to convert to embed URL"),
    rg_api: RedGifsApi = Depends(get_redgifs_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        if not web_url:
            raise HTTPException(status_code=422, detail="Web URL not specified")
        embed_url = rg_api.get_embed_url(web_url)
        if not embed_url:
            raise HTTPException(status_code=422, detail="Invalid web URL")
        return {'embed_url': embed_url}
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error retrieving embed URL: {str(exc)}")