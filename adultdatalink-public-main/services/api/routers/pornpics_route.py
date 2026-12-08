from core import config
from functions import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/pornpics",
    tags=["pornpics"],
    responses={404: {"description": "Not found"}}
)


def get_pornpics_api() -> PornPicsApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    headers = {
        **config.HEADERS, 
        "Origin": "https://pornpics.com",
        "Referer": "https://pornpics.com",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }

    return PornPicsApi(proxies=proxy, headers=headers)


@router.get(
    "/tags",
    summary="List all available PornPics tags",
    description="""
    Returns a dictionary of all supported PornPics tags loaded from the configuration file.
    Tags are used in `/tag-image-links` and other tag-based endpoints.
    """,
    responses={
        200: {
            "description": "List of tags",
            "content": {"application/json": {"example": {"0": "big tits", "1": "teen", "2": "asian"}}}
        },
        500: {"description": "Failed to load tags file"}
    },
    tags=["PornPics Tags"]
)
async def get_pornpics_tags(
    request: Request,
    pp_api: PornPicsApi = Depends(get_pornpics_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        tags = {str(i): tag for i, tag in enumerate(import_tags(config.TAGS_FILE))}
        return tags
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail="Failed to load tags")


@router.get(
    "/tag-image-links",
    summary="Get direct image URLs for a PornPics tag",
    description="""
    Scrapes the tag page (e.g., `/big-tits/`) and extracts **direct image URLs** from gallery previews.
    """,
    responses={
        200: {
            "description": "List of image URLs",
            "content": {"application/json": {"example": {"urls": ["https://cdni.pornpics.com/...jpg"]}}}
        },
        422: {"description": "Missing or empty tag"},
        404: {"description": "No images found for tag"},
        400: {"description": "Scraping error"}
    },
    tags=["PornPics Tags"]
)
async def get_pornpics_image_links(
    request: Request,
    tag: str = Query(..., description="PornPics tag name (e.g., 'big tits')", example="big tits"),
    pp_api: PornPicsApi = Depends(get_pornpics_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        tag = tag.strip().lower()
        if not tag:
            raise HTTPException(status_code=422, detail="Tag is required")

        result = pp_api.scrape_pornpics(tag)
        if not result:
            raise HTTPException(status_code=404, detail=f"No images found for tag: {tag}")

        return {"urls": result}
    except HTTPException:
        raise
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="Failed to scrape tag images")


@router.get(
    "/gallery-image-links",
    summary="Extract all image URLs from a PornPics gallery",
    description="""
    Given a full gallery URL, returns **all direct image links** inside the gallery.
    Also includes metadata: views, rating, tags.
    """,
    responses={
        200: {
            "description": "Gallery images and metadata",
            "content": {
                "application/json": {
                    "example": {
                        "gallery": "https://www.pornpics.com/galleries/...",
                        "views": 125000,
                        "rating": 98,
                        "tags": [["/big-tits/", "Big Tits"]],
                        "link_list": ["https://cdni.pornpics.com/...jpg"]
                    }
                }
            }
        },
        422: {"description": "Invalid or missing gallery URL"},
        400: {"description": "Not a valid PornPics gallery or scraping failed"}
    },
    tags=["PornPics Galleries"]
)
async def get_pornpics_gallery_links(
    request: Request,
    gallery: str = Query(..., description="Full PornPics gallery URL", example="https://www.pornpics.com/galleries/..."),
    pp_api: PornPicsApi = Depends(get_pornpics_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        gallery = gallery.strip()
        if not gallery or "pornpics.com" not in gallery:
            raise HTTPException(status_code=422, detail="Valid PornPics gallery URL required")

        result = pp_api.scrape_pp_gallery(gallery)
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])

        return result
    except HTTPException:
        raise
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="Failed to scrape gallery")


@router.get(
    "/search",
    summary="Search PornPics galleries by keyword",
    description="""
    Perform a full-text search on PornPics and return matching galleries with preview images and titles.
    """,
    responses={
        200: {
            "description": "Search results",
            "content": {
                "application/json": {
                    "example": {
                        "query": "asian teen",
                        "posts": [
                            {
                                "gallery_url": "https://www.pornpics.com/galleries/...",
                                "image_url": "https://cdni.pornpics.com/...jpg",
                                "title": "Cute Asian teen strips..."
                            }
                        ]
                    }
                }
            }
        },
        422: {"description": "Invalid query"},
        404: {"description": "No results found"},
        400: {"description": "Search failed"}
    },
    tags=["PornPics Search"]
)
async def search_pornpics(
    request: Request,
    query: str = Query(..., description="Search term", example="big tits milf"),
    pp_api: PornPicsApi = Depends(get_pornpics_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        query = query.strip()
        if not query:
            raise HTTPException(status_code=422, detail="Query is required")

        if re.search(r'http[s]?://|www\.|\.[a-z]{2,}', query):
            raise HTTPException(status_code=422, detail="Query cannot contain URLs")

        result = pp_api.search_pornpics(query)
        if "error" in result or not result.get("posts"):
            raise HTTPException(status_code=404, detail=f"No results for: {query}")

        return result
    except HTTPException:
        raise
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=400, detail="Search failed")


@router.get(
    "/filter",
    summary="Browse PornPics galleries by popularity, recency, rating, etc.",
    description="""
    Retrieve galleries sorted by **filter type** (e.g., most popular, top rated) and **time range** (weekly, monthly, all-time).
    
    **Supported Filters**:
    - `popular` – Most popular galleries
    - `recent` – Newly uploaded
    - `rating` – Highest user-rated
    - `likes` – Most liked
    - `views` – Most viewed
    - `comments` – Most commented

    **Time Ranges**:
    - `weekly` (default)
    - `month`
    - `all-time`

    Results are scraped in real-time and include gallery URL, preview image, and title.
    """,
    responses={
        200: {
            "description": "Successfully retrieved filtered galleries",
            "content": {
                "application/json": {
                    "example": {
                        "filter": "popular",
                        "time": "weekly",
                        "total": 20,
                        "galleries": [
                            {
                                "gallery_url": "https://www.pornpics.com/galleries/cute-midget-mini-julieta-takes-selfies-while-modelling-sexy-lingerie-67633414/",
                                "image_url": "https://cdni.pornpics.com/460/3/3/67633414/67633414_006_c436.jpg",
                                "title": ""
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid filter or time parameter",
            "content": {"application/json": {"example": {"detail": "Invalid filter_type. Must be one of: popular, recent, ..."}}}
        },
        404: {
            "description": "No galleries found for the given filter",
            "content": {"application/json": {"example": {"detail": "No galleries found for filter: popular (weekly)"}}}
        },
        500: {
            "description": "Internal server error during scraping",
            "content": {"application/json": {"example": {"detail": "Request failed"}}}
        }
    },
    tags=["PornPics Browse"]
)
async def get_pornpics_by_filter(
    request: Request,
    filter_type: Optional[str] = Query(
        "popular",
        description="Sorting criteria for galleries",
        example="popular"
    ),
    time: Optional[str] = Query(
        "weekly",
        description="Time period for the filter",
        example="weekly"
    ),
    pp_api: PornPicsApi = Depends(get_pornpics_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Fetch galleries from PornPics sorted by filter and time range.

    Parameters:
    - **filter**: Type of sorting (`popular`, `recent`, etc.)
    - **time**: Time scope (`weekly`, `month`, `all-time`)
    - **request**: FastAPI request for logging

    Returns:
    - JSON with filter metadata and list of galleries

    Raises:
    - **400**: Invalid filter/time combo
    - **404**: No results
    - **500**: Scraping/network error
    """
    try:
        cache_key = generate_cache_key({
            'route': '/pornpics/filter',
            'filter_type': filter_type,
            'time': time
        })

        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        result = pp_api.scrape_pp_filter(filter_type=filter_type, time_filter=time)

        if "error" in result:
            error_msg = result["error"]
            if "Invalid" in error_msg:
                raise HTTPException(status_code=400, detail=error_msg)
            elif "failed to fetch" in error_msg.lower():
                raise HTTPException(status_code=404, detail=f"No galleries found for filter: {filter_type} ({time})")
            else:
                raise HTTPException(status_code=500, detail=error_msg)

        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result

    except HTTPException:
        raise
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail="Failed to retrieve filtered galleries")


@router.get(
    "/pornstars",
    summary="Search pornstars with advanced filters",
    description="""
        Search pornstars on **PornPics** using powerful, combinable filters.

        ---

        ### Available Filters (all optional)

        - **`orientation`**  
          Values: `straight`, `gay`, `shemale`  
          _Example_: `gay`

        - **`gender`**  
          Values: `female`, `male`  
          _Example_: `female`

        - **`body`**  
          Values: `bbw`, `petite`, `skinny`, `tall`, `short`  
          _Example_: `bbw`

        - **`hair`**  
          Values: `blonde`, `brunette`, `redhead`  
          _Example_: `blonde`

        - **`tits`**  
          Values: `big-tits`, `tiny-tits`, `fake-tits`, `natural-tits`  
          _Example_: `big-tits`

        - **`ethnicity`**  
          Values: `white`, `black`, `latina`, `asian`, `indian`  
          _Example_: `asian`

        - **`nationality`**  
          2-letter country code (ISO 3166-1 alpha-2)  
          _Examples_: `us`, `gb`, `jp`, `de`, `br`, `ru`  
          _Example_: `us`

        - **`age`**  
          Values: `teen`, `mature`, `milf`, `granny`  
          _Example_: `teen`

        - **`sort`** *(default: `popular`)*  
          Values: `popular`, `date`, `trending`, `sum` (most galleries), `name`  
          _Example_: `trending`

        - **`page`** *(≥1)*  
          Page number for pagination  
          _Example_: `2`

        ---

        ### Pagination
        Use `page=1`, `page=2`, etc., to navigate results.  
        Combine with any filters for precise control.

        ---

        ### Response
        Returns a list of pornstars with:
        - **Name**
        - **Profile URL**
        - **Gallery count**
        - **Country flag**
        - **Preview image**

        > **Tip**: Combine filters like `?body=bbw&hair=blonde&sort=trending&page=1` for targeted results.

        ---

        **Example Request**:
        GET /pornpics/pornstars?body=bbw&hair=blonde&sort=trending
    """,
    responses={
        200: {
            "description": "List of pornstars matching filters",
            "content": {
                "application/json": {
                    "example": {
                        "page": 1,
                        "total": 48,
                        "filters": {"body": "bbw", "hair": "blonde"},
                        "pornstars": [
                            {
                                "name": "Dani Daniels",
                                "url": "https://www.pornpics.com/pornstars/dani-daniels/",
                                "galleries": 1423,
                                "flag": "US",
                                "image": "https://cdni.pornpics.com/460/7/105/83027665/83027665_076_0140.jpg"
                            }
                        ]
                    }
                }
            }
        },
        400: {"description": "Invalid filter value"},
        404: {"description": "No pornstars found"},
        500: {"description": "Scraping failed"}
    },
    tags=["PornPics Pornstars"]
)
async def search_pornstars(
    request: Request,
    orientation: Optional[str] = Query(
        None,
        description="Orientation filter",
        example="straight",
        regex="^(straight|gay|shemale)$"
    ),
    gender: Optional[str] = Query(
        None,
        description="Gender filter",
        example="female",
        regex="^(female|male)$"
    ),
    body: Optional[str] = Query(
        None,
        description="Body type",
        example="bbw",
        regex="^(bbw|petite|skinny|tall|short)$"
    ),
    hair: Optional[str] = Query(
        None,
        description="Hair color",
        example="blonde",
        regex="^(blonde|brunette|redhead)$"
    ),
    tits: Optional[str] = Query(
        None,
        description="Breast size/type",
        example="big-tits",
        regex="^(big-tits|tiny-tits|fake-tits|natural-tits)$"
    ),
    ethnicity: Optional[str] = Query(
        None,
        description="Ethnicity",
        example="asian",
        regex="^(white|black|latina|asian|indian)$"
    ),
    nationality: Optional[str] = Query(
        None,
        description="2-letter country code (ISO 3166-1 alpha-2)",
        example="us",
        regex="^[a-z]{2}$"
    ),
    age: Optional[str] = Query(
        None,
        description="Age category",
        example="teen",
        regex="^(teen|mature|milf|granny)$"
    ),
    sort: Optional[str] = Query(
        "popular",
        description="Sort order",
        example="trending",
        regex="^(popular|date|trending|sum|name)$"
    ),
    page: Optional[int] = Query(
        1,
        ge=1,
        description="Page number (starts at 1)",
        example=2
    ),
    pp_api: PornPicsApi = Depends(get_pornpics_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    """
    Search pornstars with full filter support and pagination.
    All parameters are optional. Combine any number of filters.
    """
    try:
        # Build filter dict for cache & logging
        filters = {
            "orientation": orientation,
            "gender": gender,
            "body": body,
            "hair": hair,
            "tits": tits,
            "ethnicity": ethnicity,
            "nationality": nationality,
            "age": age,
            "sort": sort,
            "page": page
        }

        cache_key = generate_cache_key({
            'route': '/pornpics/pornstars',
            'filters': {k: v for k, v in filters.items() if v is not None}
        })

        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        result = pp_api.search_pornstars_with_filters(
            orientation=orientation,
            gender=gender,
            body=body,
            hair=hair,
            tits=tits,
            ethnicity=ethnicity,
            nationality=nationality,
            age=age,
            sort=sort if sort != "popular" else None,  # default is empty
            page=page
        )

        if "error" in result:
            error_msg = result["error"]
            if any(x in error_msg.lower() for x in ["invalid", "not allowed", "regex"]):
                raise HTTPException(status_code=400, detail=error_msg)
            raise HTTPException(status_code=404, detail="No pornstars found with the given filters")

        # Add filters to response for transparency
        result["filters"] = {k: v for k, v in filters.items() if v is not None}

        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result

    except HTTPException:
        raise
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail="Failed to search pornstars")


@router.get(
    "/pornstar-list",
    summary="Get large list of pornstars (optimized for bulk data)",
    description="""
    Returns **all pornstars** in a lightweight format (no images) for bulk processing.

    ### Optional Filters:
    - `letter`: Filter by first letter (a–z)
    - `orientation`: gay, shemale (for sub-sections)

    Ideal for building databases, autocomplete, or analytics.
    """,
    responses={
        200: {
            "description": "List of pornstars (name, URL, gallery count)",
            "content": {
                "application/json": {
                    "example": {
                        "total": 12345,
                        "letter": "a",
                        "pornstars": [
                            {"name": "AJ Applegate", "url": "/pornstars/aj-applegate/", "galleries": 1146},
                            {"name": "Aaliyah Ca Pelle", "url": "/pornstars/aaliyah-ca-pelle/", "galleries": 8}
                        ]
                    }
                }
            }
        },
        400: {"description": "Invalid letter"},
        404: {"description": "No pornstars found"},
        500: {"description": "Scraping failed"}
    },
    tags=["PornPics Pornstars"]
)
async def get_pornstars_list(
    request: Request,
    letter: Optional[str] = Query(None, regex="^[a-z]$", description="Filter by first letter"),
    orientation: Optional[str] = Query(None, description="gay or shemale sub-list"),
    pp_api: PornPicsApi = Depends(get_pornpics_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/pornpics/pornstars-list',
            'letter': letter,
            'orientation': orientation
        })

        cached = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached:
            return cached

        result = pp_api.get_pornstars_list(letter=letter, orientation=orientation)

        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])

        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result

    except HTTPException:
        raise
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail="Failed to retrieve pornstar list")