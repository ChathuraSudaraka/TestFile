from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/auntmia",
    tags=["auntmia"],
    responses={404: {"description": "Not found"}}
)

def get_auntmia_api() -> AuntMiaApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return AuntMiaApi(headers=config.HEADERS, proxies=proxy)


@router.get("/feed")
async def get_auntmia_feed(
    request: Request,
    am_api: AuntMiaApi = Depends(get_auntmia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/auntmia/feed'
        })
        
        cached_feed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_feed:
            return cached_feed

        posts = am_api.scrape_feed()

        set_cache(config.INFORMATION_CACHE, cache_key, posts)
        return posts
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

@router.get("/search-by-category")
async def get_category_search(
    request: Request,
    category: Union[str, None] = None,
    am_api: AuntMiaApi = Depends(get_auntmia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/auntmia/category'
        })
        
        cached_feed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_feed:
            return cached_feed

        async with aio_open(os.path.join(config.FILES_DIR, 'valid-auntmia-categories.json'), mode='r') as file:
            VALID_CATEGORIES = json.loads(await file.read())

        valid_categories = {item['category'].lower().replace(' ', '') for item in VALID_CATEGORIES}

        if not category:
            raise HTTPException(
                status_code=400,
                detail="category name is required. Valid options: " + ", ".join(valid_categories)
            )

        category = category.lower()
        if category not in valid_categories:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category name '{category}'. Valid options: " + ", ".join(valid_categories)
            )

        posts = am_api.scrape_category(category)

        set_cache(config.INFORMATION_CACHE, cache_key, posts)
        return posts
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))

   
@router.get("/scrape-gallery")
async def scrape_gallery_route(
    request: Request,
    gallery_id: Union[str, None] = None,
    am_api: AuntMiaApi = Depends(get_auntmia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Scrape detailed information for a specific gallery using its URL.
    
    Args:
        request (Request): The FastAPI request object.
        gallery_id (str): The URL or URL-compatible identifier of the gallery to scrape.
        am_api (AuntMiaApi): The API client for scraping auntmia.com.
    
    Returns:
        Dict: A dictionary containing detailed gallery information (site, title, model info,
              category info, tags, images, related content).
    
    Raises:
        HTTPException: If the gallery_id is invalid or an error occurs during scraping.
    """
    try:
        if not gallery_id:
            raise HTTPException(
                status_code=400,
                detail="Gallery ID (URL) is required."
            )

        cache_key = generate_cache_key({
            'route': '/auntmia/scrape-gallery',
            'gallery_id': gallery_id
        })
        
        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        gallery_data = am_api.scrape_gallery(gallery_url=gallery_id, category=None)
        
        if not gallery_data or not gallery_data.get("title"):
            raise HTTPException(
                status_code=404,
                detail=f"No valid data found for gallery ID '{gallery_id}'."
            )

        set_cache(config.INFORMATION_CACHE, cache_key, gallery_data)
        return gallery_data

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=f"Error scraping gallery: {str(exc)}")


@router.get("/search-by-model")
async def get_model_search(
    request: Request,
    model_name: Union[str, None] = None,
    am_api: AuntMiaApi = Depends(get_auntmia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Search for galleries by model name and scrape detailed information for each gallery.
    
    Args:
        request (Request): The FastAPI request object.
        model_name (Union[str, None]): The model name to search for (e.g., 'Aletta Ocean').
    
    Returns:
        List[Dict]: A list of dictionaries containing detailed gallery information.
    
    Raises:
        HTTPException: If the model name is invalid or an error occurs during scraping.
    """
    try:
        if not model_name:
            raise HTTPException(
                status_code=400,
                detail="Model name is required."
            )

        # Normalize model name
        model_name = model_name.lower().strip()

        # Generate cache key based on model name
        cache_key = generate_cache_key({
            'route': '/auntmia/search-by-model',
            'model': model_name
        })
        
        # Check cache
        cached_feed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_feed:
            return cached_feed

        model_galleries = am_api.scrape_model(model_name)
        if not model_galleries:
            raise HTTPException(
                status_code=404,
                detail=f"No information found for model '{model_name}'."
            )

        set_cache(config.INFORMATION_CACHE, cache_key, model_galleries)
        return model_galleries

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/search")
async def get_search(
    request: Request,
    query: Union[str, None] = None,
    am_api: AuntMiaApi = Depends(get_auntmia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Search for galleries by query and scrape detailed information for each gallery.
    
    Args:
        request (Request): The FastAPI request object.
        query (Union[str, None]): The search query (e.g., 'big boobs').
    
    Returns:
        List[Dict]: A list of dictionaries containing detailed gallery information.
    
    Raises:
        HTTPException: If the query is invalid or an error occurs during scraping.
    """
    try:
        if not query:
            raise HTTPException(
                status_code=400,
                detail="Search query is required."
            )

        # Normalize query
        query = query.lower().strip()

        # Generate cache key based on query
        cache_key = generate_cache_key({
            'route': '/auntmia/search',
            'query': query
        })
        
        # Check cache
        cached_feed = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_feed:
            return cached_feed

        search_results = am_api.scrape_search(query)
        if not search_results:
            raise HTTPException(
                status_code=404,
                detail=f"No information found for query '{query}'."
            )

        set_cache(config.INFORMATION_CACHE, cache_key, search_results)
        return search_results

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/search-pornstars")
async def search_pornstars_route(
    request: Request,
    race: Union[str, None] = None,
    nationality: Union[str, None] = None,
    body: Union[str, None] = None,
    am_api: AuntMiaApi = Depends(get_auntmia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Search for pornstars by race, nationality, and body type filters.
    
    Args:
        request (Request): The FastAPI request object.
        race (Union[str, None], optional): Race filter (e.g., 'latina', 'white', 'black').
        nationality (Union[str, None], optional): Nationality filter (e.g., 'argentine', 'american').
        body (Union[str, None], optional): Body type filter (e.g., 'curvy', 'chubby', 'slim').
        am_api (AuntMiaApi): The API client for scraping auntmia.com.
    
    Returns:
        List[Dict]: A list of dictionaries containing pornstar information (thumbnail_url, gallery_url, title, category).
    
    Raises:
        HTTPException: If an error occurs during scraping.
    """
    try:
        # Generate cache key based on filters
        cache_key = generate_cache_key({
            'route': '/auntmia/search-pornstars',
            'race': race.lower() if race else None,
            'nationality': nationality.lower() if nationality else None,
            'body': body.lower() if body else None
        })
        
        # Check cache
        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        # Perform the search
        results = am_api.search_pornstars(race=race, nationality=nationality, body=body)
        
        if not results:
            raise HTTPException(
                status_code=404,
                detail="No pornstars found for the specified filters."
            )

        # Cache the results
        set_cache(config.INFORMATION_CACHE, cache_key, results)
        return results

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail=str(exc))