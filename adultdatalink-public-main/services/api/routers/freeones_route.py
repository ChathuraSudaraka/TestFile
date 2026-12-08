from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/freeones",
    tags=["freeones"],
    responses={404: {"description": "Not found"}}
)

def get_freeones_api() -> FreeonesApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return FreeonesApi(proxies=proxy, headers=config.HEADERS)

@router.get("/model-information")
async def get_model_information(
    request: Request,
    model_name: Union[str, None] = Query(None, description="Name of the model to fetch data for"),
    fa_api: FreeonesApi = Depends(get_freeones_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        cache_key = generate_cache_key({
            'route': '/freeones/model-information',
            'name': model_name
        })

        cached_info = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_info:
            return cached_info

        if model_name:
            data = fa_api.scrape_model_bio(model_name)
            set_cache(config.INFORMATION_CACHE, cache_key, data)
            return {'data': data}
        else:
            raise HTTPException(status_code=422, detail='Validation error: Model not found')

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=404, detail='Model not found')
