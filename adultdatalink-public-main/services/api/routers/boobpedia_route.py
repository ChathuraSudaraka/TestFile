from core import config
from functions import *
from dependencies import verify_api_key, application_logger



router = APIRouter(
    prefix="/boobpedia",
    tags=["boobpedia"],
    responses={404: {"description": "Not found"}}
)

def get_boobpedia_api() -> BoobpediaApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    headers = {
        **config.HEADERS, 
        "Origin": "https://www.boobpedia.com",
        "Referer": "https://www.boobpedia.com",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    return BoobpediaApi(proxies=proxy, headers=headers)


@router.get(
    "/search-model-by-features",
    summary="Retrieve a list of performers from Boobpedia for a single category",
    description="""
    Fetches a list of performers from Boobpedia that belong to the specified category.
    The category is automatically normalized to match Boobpedia's format:
    - **Bra Sizes**: Input like '32D' or '36DD' is converted to '32D_bra' or '36DD_bra'. Band sizes must be even numbers from 26 to 60.
    - **Cup Sizes**: Input like 'DD' or 'hh' is converted to 'DD_cup' or 'HH_cup' (capitalized).
    - **Metric Cup Sizes**: Input like 'h' or 'K' is converted to 'H_metric_cup' or 'K_metric_cup' (capitalized).
    - **Other Categories**: Input like 'Natural boobs' or 'Large areolas' is used as-is, but must match exactly.

    **Available Categories**:
    - **Cup Sizes**:
      - **Single**: C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z
      - **Double**: DD, EE, FF, GG, HH, II, JJ, KK, LL, MM, NN, OO, PP, QQ, RR, SS, TT, UU, VV, WW, XX, YY, ZZ
      - **Triple**: DDD, EEE, FFF, GGG, HHH, III, JJJ, KKK, LLL, MMM, NNN, OOO, PPP, QQQ, RRR, SSS, TTT, UUU, VVV, WWW, XXX, YYY, ZZZ
    - **Metric Cup Sizes**: C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z
    - **Bra Sizes**: Any combination of band size (26 to 60, even numbers) and cup size (e.g., '32D', '36DD', '28GG')
    - **Boob Types**:
      - Natural boobs
      - Enhanced boobs
      - Silicone implants
      - Saline implants
      - String implants
      - Missile boobs
    - **Nipple Types**:
      - Long nipples
      - Puffy nipples
      - Pierced nipples
      - Inverted nipples
    - **Areola Types**:
      - Large areolas
      - Small areolas

    **Input Rules**:
    - The category is case-insensitive for cup sizes and metric cup sizes (e.g., 'dd' or 'DD' both work).
    - Bra sizes must include a valid band size (e.g., '32D', not 'D').
    - Other categories (e.g., 'Natural boobs') are case-sensitive and must match exactly.
    - A single category is required.
    - Results are sorted alphabetically.
    - Pagination is applied using `limit` and `offset`.
    - Results are cached for repeated queries to improve performance.

    **Example Queries**:
    - `category=DD`: Returns performers in the 'DD_cup' category.
    - `category=32D`: Returns performers in the '32D_bra' category.
    - `category=Natural boobs`: Returns performers in the 'Natural_boobs' category.
    - `category=H`: Returns performers in the 'H_cup' category (not 'H_metric_cup' unless specified).

    **Notes**:
    - Invalid categories (e.g., '32Z', 'Invalid category') will raise a 400 error with a descriptive message.
    - Large categories (e.g., 'D_cup' with 10,000+ performers) may take longer due to pagination on Boobpedia's site.
    - Use `limit` and `offset` to paginate results for large categories.
    """,
    responses={
        200: {
            "description": "List of performers with metadata",
            "content": {
                "application/json": {
                    "example": {
                        "total": 500,
                        "performers": [
                            {
                                "name": "Addison Bound",
                                "url": "https://www.boobpedia.com/boobs/Addison_Bound"
                            },
                            {
                                "name": "Dolly Fox",
                                "url": "https://www.boobpedia.com/boobs/Dolly_Fox"
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid parameters or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid category: 32Z. Band must be 26-60 (even), cup must be a valid single, double, or triple cup size."}
                }
            }
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {"detail": "Internal server error: Connection timeout"}
                }
            }
        }
    },
    tags=["Performers List"]
)
async def search_model_by_features(
    request: Request,
    category: str = Query(..., description="The category to search, e.g., 'DD', '32D', 'Natural boobs', 'H'. Converted to 'DD_cup', '32D_bra', 'Natural_boobs', 'H_cup' respectively. Other categories must match exactly (e.g., 'Large areolas')."),
    limit: int = Query(200, ge=1, description="Maximum number of performers to return (1 or more)."),
    offset: int = Query(0, ge=0, description="Offset for pagination (0 or more)."),
    boobpedia_api: BoobpediaApi = Depends(get_boobpedia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        if not category:
            raise ValueError("A category is required")

        cache_key = generate_cache_key({
            'route': '/boobpedia/search-model-by-features',
            'category': category,
            'limit': limit,
            'offset': offset
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        performers = boobpedia_api.get_performers(category=category)
        total = len(performers)
        paginated_performers = performers[offset:offset + limit]

        result = {
            'total': total,
            'performers': paginated_performers
        }

        if not result['performers']:
            raise ValueError("No performers found or failed to fetch")

        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Failed to fetch performers: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get(
    "/pornstar-information",
    summary="Retrieve details of a specific performer from Boobpedia",
    description="""
    Fetches detailed information about a specific performer from their Boobpedia page.
    
    Includes personal info, body measurements, performances, bio, image, and external links.
    
    Results are cached for repeated queries.
    """,
    responses={
        200: {
            "description": "Performer details",
            "content": {
                "application/json": {
                    "example": {
                        "personal": {
                            "also known as": "Olga, Olga Vjugina, Omega A",
                            "born": "August 2, 1989 (age 36) Saint Petersburg, Russia",
                            "years active": "2010 - 2011",
                            "ethnicity": "Caucasian",
                            "nationality": "Russian"
                        },
                        "body": {
                            "measurements": "105-65-94 cm 41-26-37 in",
                            "bra/cup size": "34I (75I) (same as HH cup)",
                            "boobs": "Natural",
                            "height": "1.72 m (5 ft 7 1⁄2 in)",
                            "weight": "132 lb (60 kg)",
                            "body type": "Slim",
                            "eye color": "Blue",
                            "hair": "Brown, Blonde Long, Straight",
                            "underarm hair": "Shaved",
                            "pubic hair": "Trimmed"
                        },
                        "performances": {
                            "shown": "Topless, Bush, Full frontal"
                        },
                        "bio": "Maggie Bliss is a Russian large-breasted glamour model from PinupFiles.",
                        "image": "https://www.boobpedia.com/wiki/images/thumb/2/22/Magbliss.jpg/240px-Magbliss.jpg",
                        "external_links": [
                            {
                                "text": "Maggie Bliss profile on FreeOnes",
                                "url": "https://www.freeones.com/maggie-bliss"
                            }
                        ]
                    }
                }
            }
        },
        400: {
            "description": "Invalid parameters or scraping error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to fetch performer details"}
                }
            }
        },
        500: {
            "description": "Internal server error"
        }
    },
    tags=["Performer Details"]
)
async def get_performer_details(
    request: Request,
    name: str = Query(..., description="The name of the performer, e.g., 'Maggie Bliss'"),
    boobpedia_api: BoobpediaApi = Depends(get_boobpedia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
):
    try:
        cache_key = generate_cache_key({
            'route': '/boobpedia/pornstar-information',
            'name': name
        })

        cached_data = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_data:
            return cached_data

        details = boobpedia_api.get_performer_details(name)

        if not details:
            raise ValueError("No details found or failed to scrape")

        set_cache(config.INFORMATION_CACHE, cache_key, details)
        return details

    except ValueError as ve:
        log_endpoint_error(application_logger(), ve, request)
        raise HTTPException(status_code=400, detail=f"Failed to fetch performer details: {str(ve)}")
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")