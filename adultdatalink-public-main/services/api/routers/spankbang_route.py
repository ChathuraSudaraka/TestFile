from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/spankbang",
    tags=["spankbang"],
    responses={404: {"description": "Not found"}}
)


def get_spankbang_api() -> SpankBangApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return SpankBangApi(proxies=proxy, headers=config.HEADERS)


@router.get("/feed")
async def get_spankbang_feed(
    request: Request,
    section: str = Query("trending", description="Section: recommended, trending, new, popular"),
    quality: Union[str, None] = Query(None, description="Quality: 720, 1080, 4k"),
    min_duration: Union[int, None] = Query(None, description="Min duration: 10, 20, 40"),
    page: int = Query(1, ge=1, description="Page number"),
    sb_api: SpankBangApi = Depends(get_spankbang_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/spankbang/feed',
            'section': section,
            'quality': quality,
            'min_duration': min_duration,
            'page': page,
        })
        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        videos = sb_api.scrape_videos(
            section=section,
            quality=quality,
            min_duration=min_duration,
            page=page,
        )
        result = {"videos": videos}
        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))
