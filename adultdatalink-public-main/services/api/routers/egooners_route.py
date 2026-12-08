from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/egooners",
    tags=["egooners"],
    responses={404: {"description": "Not found"}}
)


def get_egooners_api() -> EgoonersApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return EgoonersApi(proxies=proxy, headers=config.HEADERS)


@router.get("/feed")
async def get_egooners_feed(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(24, ge=1, le=40, description="Items per page"),
    eg_api: EgoonersApi = Depends(get_egooners_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({'route': '/egooners/feed', 'page': page, 'per_page': per_page})
        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        videos = eg_api.scrape_feed(page=page, per_page=per_page)
        result = {"videos": videos}
        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/search")
async def get_egooners_search(
    request: Request,
    query: str = Query(..., min_length=1, description="Search query"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(24, ge=1, le=40, description="Items per page"),
    eg_api: EgoonersApi = Depends(get_egooners_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({'route': '/egooners/search', 'query': query, 'page': page, 'per_page': per_page})
        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        videos = eg_api.scrape_search(query=query, page=page, per_page=per_page)
        result = {"videos": videos}
        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/video-info")
async def get_egooners_video_info(
    request: Request,
    video_url: str = Query(..., min_length=1, description="Full Egooners video URL"),
    eg_api: EgoonersApi = Depends(get_egooners_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({'route': '/egooners/video-info', 'video_url': video_url})
        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        info = eg_api.scrape_video_info(video_url=video_url)
        set_cache(config.INFORMATION_CACHE, cache_key, info)
        return info
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))
