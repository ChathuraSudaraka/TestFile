from core import config
from functions import *
from dependencies import verify_api_key, application_logger



router = APIRouter(
    prefix="/pimpandhost",
    tags=["pimpandhost"],
    responses={404: {"description": "Not found"}}
)


def get_pimpandhost_api() -> PimpAndHostApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return PimpAndHostApi(proxies=proxy, headers=config.HEADERS)


@router.get("/categories")
async def get_pimpandhost_tags(
    request: Request, 
    filter_: Union[str, None] = Query(None, description="Filter for categories, * = all, None = trending, letter = all tags that start with that letter"),
    ph_api: PimpAndHostApi = Depends(get_pimpandhost_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
    ) -> Union[dict, None]:
    try:

        data = ph_api.get_categories(filter_=filter_)
        return data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/pornstars")
async def get_pimpandhost_pornstars(
    request: Request, 
    filter_: Union[str, None] = Query(None, description="Filter for categories, None = trending, letter = all tags that start with that letter"),
    ph_api: PimpAndHostApi = Depends(get_pimpandhost_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
    ) -> Union[dict, None]:
    try:

        data = ph_api.get_pornstars(filter_=filter_)
        return data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/gifs")
async def get_pimpandhost_gifs(
    request: Request, 
    page: Union[int, None] = Query(10, le=100, ge=1, description="Number of results to return (max 100)"),
    per_page: Union[int, None] = Query(1, ge=1, description="Page number to return (positive integer)"),
    ph_api: PimpAndHostApi = Depends(get_pimpandhost_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
    ) -> Union[dict, None]:
    try:

        data = ph_api.scrape_gifs(page=page, per_page=per_page)
        return data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/category-media")
async def get_pimpandhost_category_media(
    request: Request, 
    category: Union[str, None] = Query(None, description="category media (eg. Amateur)"), 
    page: Union[int, None] = Query(10, le=100, ge=1, description="Number of results to return (max 100)"),
    per_page: Union[int, None] = Query(1, ge=1, description="Page number to return (positive integer)"),
    ph_api: PimpAndHostApi = Depends(get_pimpandhost_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
    ) -> Union[dict, None]:
    try:

        data = ph_api.scrape_category_media(category=category, page=page, per_page=per_page)
        return data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/pornstar-media")
async def get_pimpandhost_pornstar_media(
    request: Request, 
    pornstar: Union[str, None] = Query(None, description="Pornstar name (eg. Mia Khalifa)"), 
    page: Union[int, None] = Query(10, le=100, ge=1, description="Number of results to return (max 100)"),
    per_page: Union[int, None] = Query(1, ge=1, description="Page number to return (positive integer)"),
    ph_api: PimpAndHostApi = Depends(get_pimpandhost_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
    ) -> Union[dict, None]:
    try:

        data = ph_api.scrape_pornstar_media(pornstar=pornstar, page=page, per_page=per_page)
        return data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/trending-images")
async def get_pimpandhost_trending_images(
    request: Request,
    ph_api: PimpAndHostApi = Depends(get_pimpandhost_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Union[dict, None]:
    try:

        data = ph_api.scrape_trending_images()
        return data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

