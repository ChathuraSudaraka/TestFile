from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/hqporner",
    tags=["hqporner"],
    responses={404: {"description": "Not found"}}
)


def get_hqporner_api() -> HqpornerApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return HqpornerApi(proxies=proxy, headers=config.HEADERS)


@router.get("/feed")
async def get_hqporner_feed(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    hq_api: HqpornerApi = Depends(get_hqporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({'route': '/hqporner/feed', 'page': page})
        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        videos = hq_api.scrape_feed(page=page)
        result = {"videos": videos}
        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/search")
async def get_hqporner_search(
    request: Request,
    query: str = Query(..., min_length=1, description="Search query"),
    page: int = Query(1, ge=1, description="Page number"),
    hq_api: HqpornerApi = Depends(get_hqporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({'route': '/hqporner/search', 'query': query, 'page': page})
        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        videos = hq_api.scrape_search(query=query, page=page)
        result = {"videos": videos}
        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/video-info")
async def get_hqporner_video_info(
    request: Request,
    video_url: str = Query(..., min_length=1, description="Full HQPorner video URL"),
    hq_api: HqpornerApi = Depends(get_hqporner_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({'route': '/hqporner/video-info', 'video_url': video_url})
        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        info = hq_api.scrape_video_info(video_url=video_url)
        set_cache(config.INFORMATION_CACHE, cache_key, info)
        return info
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))
