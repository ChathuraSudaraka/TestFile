from core import config
from functions import *
from database import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/sexstories",
    tags=["sexstories"],
    responses={404: {"description": "Not found"}}
)


THEMES = {
    "1": "Alien", "2": "Anal", "3": "Asian", "111": "Ass to mouth", "112": "Ass to pussy",
    "4": "Authoritarian", "5": "BDSM", "6": "Bestiality", "7": "Bi-sexual", "8": "Black",
    "9": "Blackmail", "10": "Blowjob", "11": "Body modification", "12": "Bondage and restriction",
    "13": "Boy", "14": "Boy / Boy", "15": "Boys/Teen Female", "16": "Cannibalism", "17": "Cheating",
    "18": "Cock & ball torture", "19": "Coercion", "20": "Consensual Sex", "119": "Cosplay",
    "21": "Cruelty", "114": "Cuckold", "22": "Cum Swallowing", "23": "Death", "24": "Discipline",
    "25": "Domination/submission", "26": "Drug", "27": "Enema", "28": "Erotica", "29": "Exhibitionism",
    "30": "Extreme", "117": "Fan fiction", "31": "Female / Girl", "32": "Female Domination",
    "33": "Female exhibitionist", "34": "Female solo", "35": "Female/Female", "36": "First Time",
    "37": "Fisting", "38": "Foot or shoe fetish", "39": "Gay", "40": "Girls / Female",
    "41": "Girls domination", "42": "Gothic", "43": "Group Sex", "44": "Hardcore", "45": "Horror",
    "46": "Humiliation", "47": "Incest", "48": "Interracial", "49": "Job/Place-of-work",
    "50": "Lactation", "51": "Latex fetish", "52": "Latina", "53": "Lesbian", "54": "Male / Female Teens",
    "55": "Male / Females", "56": "Male / Older Female", "57": "Male Domination", "58": "Male Male/Teen Female",
    "59": "Male Solo", "60": "Male/Female", "61": "Male/Teen Female", "62": "Males / Female",
    "63": "Males / Females", "116": "Massage", "64": "Masturbation", "65": "Mature", "66": "Mind Control",
    "67": "Monster", "68": "Murder", "69": "Necrophilia", "71": "Non-consensual sex", "70": "Non-Erotic",
    "72": "Older Female / Males", "73": "Older Male / Female", "74": "Oral Sex", "118": "Pegging",
    "75": "Plumper", "76": "Pregnant", "77": "Prostitution", "78": "Rape", "79": "Reluctance",
    "120": "Role-playing", "80": "Romance", "81": "Sado-Masochism", "82": "Scatology", "83": "School",
    "84": "Slavery", "85": "Snuff", "86": "Spanking", "113": "Stockholm Syndrome", "87": "Teen",
    "88": "Teen Female Solo", "89": "Teen Female/Boy", "90": "Teen Female/Teen Female",
    "91": "Teen Male / Female", "92": "Teen Male / Teen Male", "93": "Teen Male Solo",
    "94": "Teen Male/Teen Female", "95": "Teen Male/Teen Females", "96": "Threesome", "97": "Torture",
    "98": "Toys", "99": "Transgendered", "100": "Transsexual", "101": "Transvestite", "102": "Violence",
    "103": "Virginity", "104": "Voyeurism", "105": "Water Sports/Pissing", "106": "Wife",
    "115": "Written by women", "107": "Young"
}

GENRES = {
    "1": "Fiction", "2": "Sex Joke", "3": "Poem", "5": "Diary", "6": "Essay",
    "7": "Fantasm", "8": "Fantastic", "9": "Fantasy", "10": "Information",
    "11": "News", "12": "Science-Fiction", "13": "True Story"
}


SORT_OPTIONS = ["relevance", "name", "rate", "view", "date"]


class SearchRequest(BaseModel):
    page: int = Field(1, ge=1, description="Page number (starts at 1)")
    sort: str = Field("relevance", description=f"Sort order: {', '.join(SORT_OPTIONS)}")
    keywords: Optional[str] = Field("", description="Search keywords (e.g., 'Anal')")
    category: Optional[str] = Field("", description="Category ID (e.g., '2' for Anal). See /sexstories/themes for full list")
    genre: Optional[str] = Field("", description="Genre ID (e.g., '9' for Fantasy). See /sexstories/genres for full list")
    date_begin: Optional[str] = Field("", description="Start date in YYYY-MM-DD format")
    date_end: Optional[str] = Field("", description="End date in YYYY-MM-DD format")
    type: str = Field("stories", description="Type of content to search (default: 'stories')")

    @validator("sort")
    def validate_sort(cls, v):
        if v not in SORT_OPTIONS:
            raise ValueError(f"Sort must be one of: {', '.join(SORT_OPTIONS)}")
        return v

    @validator("category")
    def validate_category(cls, v):
        if v and v not in THEMES:
            raise ValueError("Invalid category ID. Use /sexstories/themes to see valid IDs")
        return v

    @validator("genre")
    def validate_genre(cls, v):
        if v and v not in GENRES:
            raise ValueError("Invalid genre ID. Use /sexstories/genres to see valid IDs")
        return v

    @validator("date_begin", "date_end")
    def validate_date(cls, v):
        if v:
            try:
                datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Date must be in YYYY-MM-DD format")
        return v

class SearchResponse(BaseModel):
    results: Union[Dict, str, None]
    metadata: Dict


def get_sexstories_api() -> SexStoriesApi:    
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return SexStoriesApi(themes=THEMES, genres=GENRES, proxies=proxy, headers=config.HEADERS)
    

@router.get("/home")
async def get_sexstories_home(request: Request, ss_api: SexStoriesApi = Depends(get_sexstories_api), token: Dict[str, Union[str, int]] = Depends(verify_api_key)) -> Union[Dict, None]:
    """
    Retrieve the homepage content of the sex stories website.

    This endpoint fetches the main page content, including featured stories, recent updates, or other highlighted sections.

    Parameters:
    - request (Request): The FastAPI request object for logging and error handling.
    

    Returns:
    - Dict: A dictionary containing the homepage content (e.g., featured stories, sections).
    - None: If no content is retrieved.

    Raises:
    - HTTPException: 
        - 500: If an error occurs during scraping or processing (e.g., network issues, parsing errors).

    Example:
    ```
    GET /sexstories/home
    Response:
    {
        "featured": [...],
        "recent": [...],
        "sections": {...}
    }
    ```
    """
    try:
        result = ss_api.scrape_home()
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/themes")
async def get_sexstories_themes(request: Request, ss_api: SexStoriesApi = Depends(get_sexstories_api), token: Dict[str, Union[str, int]] = Depends(verify_api_key)) -> Union[Dict, None]:
    """
    Retrieve the list of available story themes.

    This endpoint returns a dictionary of theme IDs and their corresponding names, useful for filtering stories by category.

    Parameters:
    - request (Request): The FastAPI request object for logging and error handling.
    

    Returns:
    - Dict: A dictionary mapping theme IDs to theme names (e.g., {"1": "Alien", "2": "Anal"}).
    - None: If no themes are retrieved.

    Raises:
    - HTTPException:
        - 500: If an error occurs during scraping or processing (e.g., network issues, parsing errors).

    Example:
    ```
    GET /sexstories/themes
    Response:
    {
        "1": "Alien",
        "2": "Anal",
        ...
    }
    ```
    """
    try:
        result = ss_api.scrape_themes()
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/genres")
async def get_sexstories_genres(request: Request, ss_api: SexStoriesApi = Depends(get_sexstories_api), token: Dict[str, Union[str, int]] = Depends(verify_api_key)) -> Union[Dict, None]:
    """
    Retrieve the list of available story genres.

    This endpoint returns a dictionary of genre IDs and their corresponding names, useful for filtering stories by genre.

    Parameters:
    - request (Request): The FastAPI request object for logging and error handling.
    

    Returns:
    - Dict: A dictionary mapping genre IDs to genre names (e.g., {"1": "Fiction", "9": "Fantasy"}).
    - None: If no genres are retrieved.

    Raises:
    - HTTPException:
        - 500: If an error occurs during scraping or processing (e.g., network issues, parsing errors).

    Example:
    ```
    GET /sexstories/genres
    Response:
    {
        "1": "Fiction",
        "9": "Fantasy",
        ...
    }
    ```
    """
    try:
        result = ss_api.scrape_genres()
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/updates")
async def get_sexstories_updates(request: Request, page_number: Union[int, None] = None, ss_api: SexStoriesApi = Depends(get_sexstories_api), token: Dict[str, Union[str, int]] = Depends(verify_api_key)) -> Union[Dict, None]:
    """
    Retrieve recent updates from the sex stories website.

    This endpoint fetches a list of recently added or updated stories, optionally paginated by page number.

    Parameters:
    - request (Request): The FastAPI request object for logging and error handling.
    - page_number (int, optional): The page number to retrieve (starts at 1). Defaults to None (first page).
    

    Returns:
    - Dict: A dictionary containing a list of recent story updates and metadata (e.g., pagination info).
    - None: If no updates are retrieved.

    Raises:
    - HTTPException:
        - 500: If an error occurs during scraping or processing (e.g., network issues, parsing errors).

    Example:
    ```
    GET /sexstories/updates?page_number=2
    Response:
    {
        "updates": [...],
        "metadata": {"page": 2, "total_pages": 10}
    }
    ```
    """
    try:
        result = ss_api.scrape_updates(page_number=page_number)
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/authors")
async def get_sexstories_authors(request: Request, filter_: str, page_number: int = 1, ss_api: SexStoriesApi = Depends(get_sexstories_api), token: Dict[str, Union[str, int]] = Depends(verify_api_key)) -> Union[Dict, None]:
    """
    Retrieve a list of authors, filtered and paginated.

    This endpoint fetches authors based on a specified filter (e.g., by rating, name, number of stories, or date) and page number.

    Parameters:
    - request (Request): The FastAPI request object for logging and error handling.
    - filter_ (str): The filter to apply. Valid options: 'rate', 'name', 'nbstories', 'date'.
    - page_number (int): The page number to retrieve (starts at 1). Defaults to 1.
    

    Returns:
    - Dict: A dictionary containing a list of authors and metadata (e.g., pagination info).
    - None: If no authors are retrieved.

    Raises:
    - HTTPException:
        - 400: If an invalid filter is provided.
        - 500: If an error occurs during scraping or processing (e.g., network issues, parsing errors).

    Example:
    ```
    GET /sexstories/authors?filter_=rate&page_number=1
    Response:
    {
        "authors": [...],
        "metadata": {"filter": "rate", "page": 1, "total_pages": 5}
    }
    ```
    """
    try:
        if filter_ not in ['rate', 'name', 'nbstories', 'date']:
            raise HTTPException(status_code=400, detail="Invalid filter provided. Valid options: rate, name, nbstories, date")
        result = ss_api.scrape_authors(filter_=filter_, page=page_number)
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/story")
async def get_sexstory_details(request: Request, story_url: str, ss_api: SexStoriesApi = Depends(get_sexstories_api), token: Dict[str, Union[str, int]] = Depends(verify_api_key)) -> Union[Dict, None]:
    """
    Retrieve detailed information about a specific story.

    This endpoint fetches details for a story identified by its URL, including title, content, author, and metadata.

    Parameters:
    - request (Request): The FastAPI request object for logging and error handling.
    - story_url (str): The URL of the story to retrieve details for.
    

    Returns:
    - Dict: A dictionary containing story details (e.g., title, content, author, themes).
    - None: If no story details are retrieved.

    Raises:
    - HTTPException:
        - 500: If an error occurs during scraping or processing (e.g., invalid URL, network issues).

    Example:
    ```
    GET /sexstories/story?story_url=https://example.com/story/12345
    Response:
    {
        "title": "Story Title",
        "content": "...",
        "author": "Author Name",
        "themes": ["2", "20"],
        "metadata": {...}
    }
    ```
    """
    try:
        result = ss_api.scrape_story(story_url=story_url)
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        return result
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/search", response_model=SearchResponse)
async def search_sexstories(
    request: Request,
    params: SearchRequest = Depends(),
    ss_api: SexStoriesApi = Depends(get_sexstories_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    """
    Search for stories based on specified criteria.

    This endpoint allows searching for stories using various parameters such as keywords, category, genre, date range, and sorting options.

    Parameters:
    - request (Request): The FastAPI request object for logging and error handling.
    - params (SearchRequest): Query parameters for the search, including:
        - page (int): Page number (starts at 1). Default: 1.
        - sort (str): Sort order. Options: relevance, name, rate, view, date. Default: relevance.
        - keywords (str, optional): Search keywords (e.g., 'Anal'). Default: "" (all stories).
        - category (str, optional): Category ID (e.g., '2' for Anal). See /sexstories/themes. Default: "".
        - genre (str, optional): Genre ID (e.g., '9' for Fantasy). See /sexstories/genres. Default: "".
        - date_begin (str, optional): Start date in YYYY-MM-DD format. Default: "".
        - date_end (str, optional): End date in YYYY-MM-DD format. Default: "".
        - type (str): Content type to search. Default: "stories".
    

    Returns:
    - Dict: A dictionary with:
        - results: List of matching stories or content.
        - metadata: Search parameters and metadata (e.g., page, total results, URL).

    Raises:
    - HTTPException:
        - 400: If invalid category, genre, or other parameters are provided.
        - 500: If an error occurs during scraping or processing (e.g., network issues).

    Example:
    ```
    GET /sexstories/search?page=1&sort=relevance&keywords=Anal&category=2&genre=9&date_begin=2024-04-17&date_end=2025-04-18
    Response:
    {
        "results": [
            {"title": "Story 1", "url": "...", "themes": ["2"], "genres": ["9"], ...},
            ...
        ],
        "metadata": {
            "page": 1,
            "total_results": 100,
            "search_url": "...",
            "parameters": {...}
        }
    }
    ```
    """
    try:
        result = ss_api.search(
            page=params.page,
            sort=params.sort,
            keywords=params.keywords,
            category=params.category,
            genre=params.genre,
            date_begin=params.date_begin,
            date_end=params.date_end,
            type=params.type
        )
        if "error" in result:
            error_detail = result["error"]
            if "category" in error_detail.lower():
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": "Invalid category ID",
                        "valid_categories": ss_api.THEMES
                    }
                )
            if "genre" in error_detail.lower():
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": "Invalid genre ID",
                        "valid_genres": ss_api.GENRES
                    }
                )
            raise HTTPException(status_code=500, detail=error_detail)
        return {
            "results": result["results"],
            "metadata": result["metadata"]
        }
    except ValueError as ve:
        error_msg = str(ve).lower()
        if "category" in error_msg:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Invalid category ID",
                    "valid_categories": ss_api.THEMES
                }
            )
        if "genre" in error_msg:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Invalid genre ID",
                    "valid_genres": ss_api.GENRES
                }
            )
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=str(exc))