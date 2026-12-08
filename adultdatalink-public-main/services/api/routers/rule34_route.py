from core import config
from functions import *
from database import *
from dependencies import verify_api_key, application_logger



router = APIRouter(
    prefix="/rule34",
    tags=["rule34"],
    responses={404: {"description": "Not found"}}
)

def get_rule34_api() -> Rule34Api:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return Rule34Api(
            proxies=proxy, 
            headers=config.HEADERS, 
            user_id=config.CREDENTIALS["RULE34_USER_ID"], 
            api_key=config.CREDENTIALS["RULE34_API_KEY"]
        )


@router.get("/posts")
async def get_rule34_posts(
    request: Request,
    tags: Union[str, None] = Query(None, description="Tags to search for (e.g., 'boobs+ass'). Use '+' for multiple tags."),
    limit: Union[int, None] = Query(100, description="Number of posts to retrieve (max 1000)."),
    pid: Union[int, None] = Query(0, description="Page number for pagination."),
    cid: Union[int, None] = Query(None, description="Change ID in Unix time."),
    id: Union[int, None] = Query(None, description="Specific post ID to retrieve."),
    json: Union[int, None] = Query(1, description="Set to 1 for JSON response."),
    r34_api: Rule34Api = Depends(get_rule34_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieves posts from Rule34.xxx based on tags and other parameters.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/rule34/posts',
            'tags': tags,
            'limit': limit,
            'pid': pid,
            'cid': cid,
            'id': id,
            'json': json
        })

        cached_posts = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_posts:
            return cached_posts

        response = r34_api.search_posts(
            tags=tags.strip() if tags else None,
            limit=limit,
            pid=pid,
            cid=cid,
            id=id,
            json=json
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/deleted-posts")
async def get_rule34_deleted_posts(
    request: Request,
    last_id: Union[int, None] = Query(None, description="Retrieve posts with IDs above this value."),
    json: Union[int, None] = Query(1, description="Set to 1 for JSON response."),
    r34_api: Rule34Api = Depends(get_rule34_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieves deleted posts from Rule34.xxx.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/rule34/deleted-posts',
            'last_id': last_id,
            'json': json
        })

        cached_posts = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_posts:
            return cached_posts

        response = r34_api.search_deleted_posts(
            last_id=last_id,
            json=json
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/comments")
async def get_rule34_comments(
    request: Request,
    post_id: Union[int, None] = Query(None, description="ID of the post to retrieve comments for."),
    json: Union[int, None] = Query(1, description="Set to 1 for JSON response."),
    r34_api: Rule34Api = Depends(get_rule34_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieves comments for a specific post from Rule34.xxx.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/rule34/comments',
            'post_id': post_id,
            'json': json
        })

        cached_comments = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_comments:
            return cached_comments

        response = r34_api.get_comments(
            post_id=post_id,
            json=json
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/tags")
async def get_rule34_tags(
    request: Request,
    id: Union[int, None] = Query(None, description="Specific tag ID to retrieve."),
    limit: Union[int, None] = Query(100, description="Number of tags to retrieve (default 100)."),
    json: Union[int, None] = Query(1, description="Set to 1 for JSON response."),
    r34_api: Rule34Api = Depends(get_rule34_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieves tags from Rule34.xxx.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/rule34/tags',
            'id': id,
            'limit': limit,
            'json': json
        })

        cached_tags = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_tags:
            return cached_tags

        response = r34_api.get_tags(
            id=id,
            limit=limit,
            json=json
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/autocomplete")
async def get_rule34_autocomplete(
    request: Request,
    query: Union[str, None] = Query(None, description="Partial tag to get autocomplete suggestions."),
    r34_api: Rule34Api = Depends(get_rule34_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[Dict, None]:
    """
    Retrieves tag autocomplete suggestions from Rule34.xxx.
    """
    try:
        cache_key = generate_cache_key({
            'route': '/rule34/autocomplete',
            'query': query
        })

        cached_autocomplete = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_autocomplete:
            return cached_autocomplete

        response = r34_api.autocomplete(
            query=query.strip() if query else None
        )

        set_cache(config.INFORMATION_CACHE, cache_key, response)
        return response

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))