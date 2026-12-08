from core import config
from functions import *
from database import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/pornstar",
    tags=["pornstar"],
    responses={404: {"description": "Not found"}}
)


def get_freeones_api() -> FreeonesApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return FreeonesApi(proxies=proxy)
    
def get_babesandstars_api() -> BabesAndStarsApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return BabesAndStarsApi(proxies=proxy)

def get_duckduckgo_api() -> DuckDuckGoApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return DuckDuckGoApi(proxies=proxy, headers=config.HEADERS)

def get_freeones_api() -> FreeonesApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return FreeonesApi(proxies=proxy)

def get_xhamster_api() -> XhamsterApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return XhamsterApi(proxies=proxy, headers=config.HEADERS)

def get_xvideos_api() -> XvideosApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return XvideosApi(proxies=proxy, headers=config.HEADERS)

def get_eporner_api() -> EpornerApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    return EpornerApi(proxies=proxy, headers=config.HEADERS)

def get_boobpedia_api() -> BoobpediaApi:
    proxy = {'http': get_random_proxy(config.PROXIES_FILE)['proxy']}
    headers = {
        **config.HEADERS, 
        "Origin": "https://www.boobpedia.com",
        "Referer": "https://www.boobpedia.com",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    return BoobpediaApi(proxies=proxy, headers=headers)

@router.get("/social-profiles")
async def get_social_profiles(
    request: Request,
    name: Union[str, None] = Query(None, description="Name of the pornstar to get profiles"),
    ddg_api: DuckDuckGoApi = Depends(get_duckduckgo_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> dict:
    try:
        cache_key = generate_cache_key({
            'route': '/pornstar/social-profiles',
            'name': name
        })

        cached_search = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_search:
            return cached_search

        if name:
            data = ddg_api.scrape_model_information(name)
            set_cache(config.INFORMATION_CACHE, cache_key, data)
            return data
        else:
            raise HTTPException(status_code=422, detail='Validation error: name not found')

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=404, detail='Pornstar not found')


@router.get(
    "/pornstar-data",
    summary="Retrieve aggregated pornstar biography data from multiple platforms",
    description=(
        "Fetches detailed biography data for a specified pornstar from multiple platforms (Freeones, Xhamster, Xvideos, Eporner, Boobpedia). "
        "Aggregates data into a single response, avoiding duplicates, and includes a total view count with individual platform view counts. "
        "Aggregates total video count with individual platform video counts. "
        "Bios are split by site. "
        "Results are cached for performance. Requires a valid pornstar name as a query parameter."
    ),
    response_model=dict,
    responses={
        200: {
            "description": "Successfully retrieved aggregated pornstar biography data",
            "content": {
                "application/json": {
                    "example": {
                        "name": "Mia Khalifa",
                        "aliases": "Mia Callista",
                        "official_website": "None",
                        "feature_dancer": "No",
                        "date_of_birth": "February 10, 1993",
                        "age": "32",
                        "sexual_orientation": "None",
                        "astrological_sign": "Aquarius (Jan 21 - Feb 19)",
                        "profession": "Adult Model",
                        "career_status": "Retired",
                        "career_start": "2013",
                        "career_end": "2015",
                        "date_of_death": "None",
                        "place_of_birth": "Beirut",
                        "nationality": "None",
                        "country": "Lebanon",
                        "appearance": {
                            "ethnicity": "Caucasian",
                            "boobs": "Fake",
                            "bust": "86",
                            "cup": "E",
                            "bra": "34E",
                            "waist": "66 cm",
                            "hip": "101 cm",
                            "butt": "Natural",
                            "height": "165 cm",
                            "weight": "54 kg",
                            "hair_color": "Black",
                            "eye_color": "Brown",
                            "piercings": "Yes",
                            "piercing_locations": "None",
                            "tattoos": "Yes",
                            "tattoo_locations": "None",
                            "shoe_size": "40 eu",
                            "body_type": "Slim",
                            "underarm_hair": "Shaved",
                            "pubic_hair": "Trimmed"
                        },
                        "image_url": "mia-khalifa-avatar-001.jpg",
                        "avatar": "https://ic-tt-nss.xhcdn.com/a/ZDYyZjY1ZjAzOGJlMjRjODU5YjBhZmJmYTNlOTRhMDM/webp/000/098/443/avatar1.jpg",
                        "rank": "1605",
                        "total_views": 969278168,
                        "platform_views": {
                            "xhamster": 819278168,
                            "xvideos": 150000000,
                            "eporner": None
                        },
                        "total_video_count": 374,
                        "platform_video_counts": {
                            "xhamster": 187,
                            "xvideos": 100,
                            "eporner": 87
                        },
                        "platform_profile_counts": {
                            "xvideos": None,
                            "eporner": None
                        },
                        "subscribers": 187139,
                        "rating": 1.0,
                        "profile_hits": "2.3M",
                        "last_activity": "2025-04-05",
                        "tags": ["brunette", "anal"],
                        "bios": {
                            "eporner": "Mia Khalifa is a retired adult model from Lebanon.",
                            "boobpedia": "Some bio from Boobpedia if available."
                        },
                        "external_links": [{"text": "Mia Khalifa profile on FreeOnes", "url": "https://www.freeones.com/mia-khalifa"}],
                        "code": 200
                    }
                }
            }
        },
        404: {
            "description": "Pornstar not found or an error occurred during data retrieval",
            "content": {"application/json": {"example": {"detail": "Pornstar not found"}}}
        },
        422: {
            "description": "Validation error: Missing or invalid name parameter",
            "content": {"application/json": {"example": {"detail": "Validation error: name not found"}}}
        }
    },
    tags=["Pornstar Data"],
)
async def get_pornstar_data(
    request: Request,
    name: Union[str, None] = Query(
        None,
        description="The name of the pornstar to retrieve biography data for.",
        example="Mia Khalifa",
        min_length=1,
    ),
    fa_api: FreeonesApi = Depends(get_freeones_api),
    xh_api: XhamsterApi = Depends(get_xhamster_api),
    xv_api: XvideosApi = Depends(get_xvideos_api),
    ep_api: EpornerApi = Depends(get_eporner_api),
    boobpedia_api: BoobpediaApi = Depends(get_boobpedia_api),
    token: Dict[str, Union[str, int]] = Depends(verify_api_key)
) -> Dict:
    try:
        cache_key = generate_cache_key({
            'route': '/pornstar/pornstar-data',
            'name': name.lower().replace(' ', '_')
        })

        cached_search = get_cache(config.INFORMATION_CACHE, cache_key)
        if cached_search:
            return cached_search

        if not name:
            raise HTTPException(status_code=422, detail='Validation error: name not found')

        # Initialize result dictionary
        result = {
            "appearance": {
                "ethnicity": None,
                "boobs": None,
                "bust": None,
                "cup": None,
                "bra": None,
                "waist": None,
                "hip": None,
                "butt": None,
                "height": None,
                "weight": None,
                "hair_color": None,
                "eye_color": None,
                "piercings": None,
                "piercing_locations": None,
                "tattoos": None,
                "tattoo_locations": None,
                "shoe_size": None,
                "body_type": None,
                "underarm_hair": None,
                "pubic_hair": None
            },
            "performances": {
                "shown": None,
                "solo": None,
                "girl_girl": None,
                "boy_girl": None
            },
            "social_media": {
                "youtube": None,
                "instagram": None,
                "tiktok": None,
                "twitch": None,
                "x": None
            },
            "platform_views": {
                "xhamster": None,
                "xvideos": None,
                "eporner": None
            },
            "platform_video_counts": {
                "xhamster": None,
                "xvideos": None,
                "eporner": None
            },
            "platform_profile_counts": {
                "xvideos": None,
                "eporner": None
            },
            "tags": [],
            "external_links": [],
            "bios": {}
        }
        total_views = 0
        total_video_count = 0
        total_platform_hits = 0

        # Helper function to update result if data exists and is not None


        DATE_PATTERN = re.compile(r"(\w+ \d{1,2}, \d{4})")
        AGE_PATTERN = re.compile(r"age (\d+)")
        PLACE_PATTERN = re.compile(r"\)([^()]+)$")
        YEARS_ACTIVE_PATTERN = re.compile(r"\s*-\s*")

        # Async wrapper functions for synchronous API calls
        async def fetch_freeones_data(fa_api, name):
            try:
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, fa_api.scrape_model_bio, name)
            except Exception as e:
                application_logger().log(f"Freeones API error: {str(e)}")
                return {}

        async def fetch_xhamster_data(xh_api, name):
            try:
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, xh_api.scrape_pornstar_information, name.replace(" ", "-"), 1)
            except Exception as e:
                application_logger().log(f"Xhamster API error: {str(e)}")
                return {}

        async def fetch_xvideos_data(xv_api, name):
            try:
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, xv_api.scrape_star_info, name)
            except Exception as e:
                application_logger().log(f"Xvideos API error: {str(e)}")
                return {}

        async def fetch_eporner_data(ep_api, name):
            try:
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, ep_api.get_model_information, name)
            except Exception as e:
                application_logger().log(f"Eporner API error: {str(e)}")
                return {}

        async def fetch_boobpedia_data(boobpedia_api, name):
            try:
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, boobpedia_api.get_performer_details, name)
            except Exception as e:
                application_logger().log(f"Boobpedia API error: {str(e)}")
                return {}

        def update_if_present(key: str, value: Union[str, int, float, dict, list], source: str = None):
            if value is not None and (isinstance(value, (int, float)) or (isinstance(value, str) and value.strip()) or (not isinstance(value, str))):
                nonlocal total_views, total_video_count, total_platform_hits
                if key == "views" and source:
                    result["platform_views"][source] = value
                    total_views += value if isinstance(value, int) else 0
                elif key == "video_count" and source:
                    result["platform_video_counts"][source] = value
                    total_video_count += value if isinstance(value, int) else 0
                elif key == "profile_hits" and source:
                    result["platform_profile_counts"][source] = value
                    total_platform_hits += value if isinstance(value, int) else 0
                elif key == "tags":
                    if isinstance(value, dict):
                        value = list(value.keys())
                    if isinstance(value, list):
                        result[key].extend([tag for tag in value if tag not in result[key]])
                elif key == "external_links":
                    if isinstance(value, list):
                        result[key].extend([link for link in value if link not in result[key]])
                elif key == "bio" and source:
                    result["bios"][source] = value
                elif key in result["appearance"]:
                    current = result["appearance"][key]
                    if current is None or current == "" or current == "None":
                        result["appearance"][key] = value
                elif key in result["performances"]:
                    current = result["performances"][key]
                    if current is None or current == "" or current == "None":
                        result["performances"][key] = value
                elif key in result["social_media"]:
                    current = result["social_media"][key]
                    if current is None or current == "" or current == "None":
                        result["social_media"][key] = value
                else:
                    current = result.get(key)
                    if current is None or current == "" or current == "None":
                        result[key] = value

        # Execute all API calls concurrently in thread pool
        freeones_data, xhamster_data, xvideos_data, eporner_data, boobpedia_data = await asyncio.gather(
            fetch_freeones_data(fa_api, name),
            fetch_xhamster_data(xh_api, name),
            fetch_xvideos_data(xv_api, name),
            fetch_eporner_data(ep_api, name),
            fetch_boobpedia_data(boobpedia_api, name),
            return_exceptions=True
        )

        # Process Freeones API data
        if isinstance(freeones_data, dict) and freeones_data:
            for key in ["name", "aliases", "official-website", "feature-dancer", "date-of-birth", "age",
                        "sexual-orientation", "astrological-sign", "profession", "career-status",
                        "career-start", "career-end", "date-of-death", "place-of-birth", "nationality",
                        "image_url", "rank"]:
                update_if_present(key.replace("-", "_"), freeones_data.get(key))
            for key, value in freeones_data.get("appearence", {}).items():
                update_if_present(key.replace("-", "_"), value)

        # Process Xhamster API data
        if isinstance(xhamster_data, dict) and xhamster_data:
            xh_info = xhamster_data.get("pornstar_info", {})
            update_if_present("country", xh_info.get("translated_country_name"))
            update_if_present("avatar", xh_info.get("avatar"))
            update_if_present("subscribers", xh_info.get("subscribers"))
            update_if_present("rating", xh_info.get("rating"))
            update_if_present("video_count", xh_info.get("video_count"), "xhamster")
            update_if_present("views", xh_info.get("views"), "xhamster")
            update_if_present("official_website", xh_info.get("fan_club_link"))

        # Process Xvideos API data
        if isinstance(xvideos_data, dict) and xvideos_data:
            update_if_present("gender", xvideos_data.get("gender"))
            update_if_present("age", xvideos_data.get("age"))
            update_if_present("country", xvideos_data.get("country"))
            update_if_present("profile_hits", int(xvideos_data.get("profile_hits").replace(",", "")) if xvideos_data.get("profile_hits") else None, "xvideos")
            update_if_present("views", int(xvideos_data.get("total_video_views").replace(",", "")) if xvideos_data.get("total_video_views") else None, "xvideos")
            update_if_present("signed_up", xvideos_data.get("signed_up"))
            update_if_present("last_activity", xvideos_data.get("last_activity"))
            update_if_present("image_url", xvideos_data.get("profile_image"))
            update_if_present("video_count", len(xvideos_data.get("videos", [])), "xvideos")
            update_if_present("tags", xvideos_data.get("tags", {}))

        # Process Eporner API data
        if isinstance(eporner_data, dict) and (not eporner_data.get("code") or eporner_data.get("code") == 200):
            bio_info = eporner_data.get("bio_info", {})
            stats = bio_info.get("stats", {})
            attributes = bio_info.get("attributes", {})
            websites = bio_info.get("websites", {})
            update_if_present("name", bio_info.get("name"))
            update_if_present("subscribers", int(bio_info.get("subscribers").replace(",", "")) if bio_info.get("subscribers") else None)
            update_if_present("image_url", bio_info.get("image_url"))
            update_if_present("video_count", int(bio_info.get("videos_count").replace(",", "")) if bio_info.get("videos_count") else None, "eporner")
            update_if_present("rank", stats.get("rank"))
            update_if_present("profile_hits", int(stats.get("profile_views").replace(",", "")) if stats.get("profile_views") else None, "eporner")
            update_if_present("views", int(stats.get("video_views").replace(",", "")) if stats.get("video_views") else None, "eporner")
            update_if_present("country", attributes.get("country"))
            update_if_present("age", attributes.get("age"))
            update_if_present("appearance", {"ethnicity": attributes.get("ethnicity")})
            update_if_present("eye_color", attributes.get("eye"))
            update_if_present("hair_color", attributes.get("hair"))
            update_if_present("height", attributes.get("height"))
            update_if_present("weight", attributes.get("weight"))
            update_if_present("cup", attributes.get("cup"))
            if attributes.get("measurements"):
                bust, waist, hip = attributes["measurements"].split("-")
                update_if_present("bust", bust)
                update_if_present("waist", waist)
                update_if_present("hip", hip)
            update_if_present("official_website", websites.get("official"))
            update_if_present("bio", bio_info.get("biography"), "eporner")

        # Process Boobpedia API data
        if isinstance(boobpedia_data, dict) and boobpedia_data:
            update_if_present("image_url", boobpedia_data.get("image"))
            update_if_present("aliases", boobpedia_data.get("also_known_as"))
            born = boobpedia_data.get("born", "")
            if born:
                date_match = DATE_PATTERN.search(born)
                age_match = AGE_PATTERN.search(born)
                place_match = PLACE_PATTERN.search(born)
                if date_match:
                    update_if_present("date_of_birth", date_match.group(1))
                if age_match:
                    update_if_present("age", age_match.group(1))
                if place_match:
                    update_if_present("place_of_birth", place_match.group(1).strip())
            years_active = boobpedia_data.get("years_active", "")
            if years_active:
                start_end = YEARS_ACTIVE_PATTERN.split(years_active)
                update_if_present("career_start", start_end[0].strip())
                if len(start_end) > 1:
                    update_if_present("career_end", start_end[1].strip())
            update_if_present("ethnicity", boobpedia_data.get("ethnicity"))
            update_if_present("nationality", boobpedia_data.get("nationality"))
            measurements = boobpedia_data.get("measurements", "")
            if measurements:
                parts = re.split(r"\s", measurements)[0]
                if "-" in parts:
                    bust, waist, hip = parts.split("-")
                    update_if_present("bust", bust)
                    update_if_present("waist", waist)
                    update_if_present("hip", hip)
            update_if_present("bra", boobpedia_data.get("bra/cup_size"))
            update_if_present("boobs", boobpedia_data.get("boobs"))
            update_if_present("height", boobpedia_data.get("height"))
            update_if_present("weight", boobpedia_data.get("weight"))
            update_if_present("body_type", boobpedia_data.get("body_type"))
            update_if_present("eye_color", boobpedia_data.get("eye_color"))
            hair = boobpedia_data.get("hair", "")
            if hair:
                hair_parts = hair.split(",")
                update_if_present("hair_color", hair_parts[0].strip() if hair_parts else None)
            update_if_present("underarm_hair", boobpedia_data.get("underarm_hair"))
            update_if_present("pubic_hair", boobpedia_data.get("pubic_hair"))
            update_if_present("shown", boobpedia_data.get("shown"))
            update_if_present("solo", boobpedia_data.get("solo"))
            update_if_present("girl_girl", boobpedia_data.get("girl/girl"))
            update_if_present("boy_girl", boobpedia_data.get("boy/girl"))
            update_if_present("youtube", boobpedia_data.get(""))
            update_if_present("instagram", boobpedia_data.get("instagram"))
            update_if_present("tiktok", boobpedia_data.get("tiktok"))
            update_if_present("twitch", boobpedia_data.get("twitch"))
            update_if_present("x", boobpedia_data.get("x"))
            update_if_present("external_links", boobpedia_data.get("external_links", []))
            if "bio" in boobpedia_data and boobpedia_data["bio"]:
                update_if_present("bio", boobpedia_data.get("bio"), "boobpedia")

        # Set total views, video count, and profile hits
        if total_views > 0:
            result["total_views"] = total_views
        if total_video_count > 0:
            result["total_video_count"] = total_video_count
        if total_platform_hits > 0:
            result["total_platform_hits"] = total_platform_hits

        # If no data was found from any source
        if result.get("name") is None:
            raise HTTPException(status_code=404, detail="Pornstar not found")

        set_cache(config.INFORMATION_CACHE, cache_key, result)
        return result

    except HTTPException:
        raise
    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=404, detail='Pornstar not found')

# @router.get(
#     "/pornstar-data",
#     summary="Retrieve aggregated pornstar biography data from multiple platforms",
#     description=(
#         "Fetches detailed biography data for a specified pornstar from multiple platforms (Freeones, Xhamster, Xvideos, Eporner, Boobpedia). "
#         "Aggregates data into a single response, avoiding duplicates, and includes a total view count with individual platform view counts. "
#         "Aggregates total video count with individual platform video counts. "
#         "Bios are split by site. "
#         "Results are cached for performance. Requires a valid pornstar name as a query parameter."
#     ),
#     response_model=dict,
#     responses={
#         200: {
#             "description": "Successfully retrieved aggregated pornstar biography data",
#             "content": {
#                 "application/json": {
#                     "example": {
#                         "name": "Mia Khalifa",
#                         "aliases": "Mia Callista",
#                         "official_website": "None",
#                         "feature_dancer": "No",
#                         "date_of_birth": "February 10, 1993",
#                         "age": "32",
#                         "sexual_orientation": "None",
#                         "astrological_sign": "Aquarius (Jan 21 - Feb 19)",
#                         "profession": "Adult Model",
#                         "career_status": "Retired",
#                         "career_start": "2013",
#                         "career_end": "2015",
#                         "date_of_death": "None",
#                         "place_of_birth": "Beirut",
#                         "nationality": "None",
#                         "country": "Lebanon",
#                         "appearance": {
#                             "ethnicity": "Caucasian",
#                             "boobs": "Fake",
#                             "bust": "86",
#                             "cup": "E",
#                             "bra": "34E",
#                             "waist": "66 cm",
#                             "hip": "101 cm",
#                             "butt": "Natural",
#                             "height": "165 cm",
#                             "weight": "54 kg",
#                             "hair_color": "Black",
#                             "eye_color": "Brown",
#                             "piercings": "Yes",
#                             "piercing_locations": "None",
#                             "tattoos": "Yes",
#                             "tattoo_locations": "None",
#                             "shoe_size": "40 eu",
#                             "body_type": "Slim",
#                             "underarm_hair": "Shaved",
#                             "pubic_hair": "Trimmed"
#                         },
#                         "image_url": "mia-khalifa-avatar-001.jpg",
#                         "avatar": "https://ic-tt-nss.xhcdn.com/a/ZDYyZjY1ZjAzOGJlMjRjODU5YjBhZmJmYTNlOTRhMDM/webp/000/098/443/avatar1.jpg",
#                         "rank": "1605",
#                         "total_views": 969278168,
#                         "platform_views": {
#                             "xhamster": 819278168,
#                             "xvideos": 150000000,
#                             "eporner": 819278168
#                         },
#                         "total_video_count": 374,
#                         "platform_video_counts": {
#                             "xhamster": 187,
#                             "xvideos": 100,
#                             "eporner": 87
#                         },
#                         "subscribers": 187139,
#                         "rating": 1.0,
#                         "profile_hits": "2.3M",
#                         "last_activity": "2025-04-05",
#                         "tags": ["brunette", "anal"],
#                         "bios": {
#                             "eporner": "Mia Khalifa is a retired adult model from Lebanon.",
#                             "boobpedia": "Some bio from Boobpedia if available."
#                         },
#                         "external_links": [{"text": "Mia Khalifa profile on FreeOnes", "url": "https://www.freeones.com/mia-khalifa"}],
#                         "code": 200
#                     }
#                 }
#             }
#         },
#         404: {
#             "description": "Pornstar not found or an error occurred during data retrieval",
#             "content": {"application/json": {"example": {"detail": "Pornstar not found"}}}
#         },
#         422: {
#             "description": "Validation error: Missing or invalid name parameter",
#             "content": {"application/json": {"example": {"detail": "Validation error: name not found"}}}
#         }
#     },
#     tags=["Pornstar Data"],
# )
# async def get_pornstar_data(
#     request: Request,
#     name: Union[str, None] = Query(
#         None,
#         description="The name of the pornstar to retrieve biography data for.",
#         example="Mia Khalifa",
#         min_length=1,
#     ),
#     fa_api: FreeonesApi = Depends(get_freeones_api),
    # token: Dict[str, Union[str, int]] = Depends(verify_api_key),
#     xh_api: XhamsterApi = Depends(get_xhamster_api),
#     xv_api: XvideosApi = Depends(get_xvideos_api),
#     ep_api: EpornerApi = Depends(get_eporner_api),
    # token: Dict[str, Union[str, int]] = Depends(verify_api_key),
#     boobpedia_api: BoobpediaApi = Depends(get_boobpedia_api),
    # token: Dict[str, Union[str, int]] = Depends(verify_api_key)
# ) -> Dict:
#     try:
#         cache_key = generate_cache_key({
#             'route': '/pornstar/pornstar-data',
#             'name': name
#         })

#         cached_search = get_cache(config.INFORMATION_CACHE, cache_key)
#         if cached_search:
#             return cached_search

#         if not name:
#             raise HTTPException(status_code=422, detail='Validation error: name not found')


#         # Initialize result dictionary
#         result = {
#             "appearance": {
#                 "ethnicity": None,
#                 "boobs": None,
#                 "bust": None,
#                 "cup": None,
#                 "bra": None,
#                 "waist": None,
#                 "hip": None,
#                 "butt": None,
#                 "height": None,
#                 "weight": None,
#                 "hair_color": None,
#                 "eye_color": None,
#                 "piercings": None,
#                 "piercing_locations": None,
#                 "tattoos": None,
#                 "tattoo_locations": None,
#                 "shoe_size": None,
#                 "body_type": None,
#                 "underarm_hair": None,
#                 "pubic_hair": None
#             },
#             "performances": {
#                 "shown": None,
#                 "solo": None,
#                 "girl_girl": None,
#                 "boy_girl": None
#             },
#             "social_media": {
#                 "youtube": None,
#                 "instagram": None,
#                 "tiktok": None,
#                 "twitch": None,
#                 "x": None
#             },
#             "platform_views": {
#                 "xhamster": None,
#                 "xvideos": None,
#                 "eporner": None
#             },
#             "platform_video_counts": {
#                 "xhamster": None,
#                 "xvideos": None,
#                 "eporner": None
#             },
#             "platform_profile_counts": {
#                 "xvideos": None,
#                 "eporner": None
#             },
#             "tags": [],
#             "external_links": [],
#             "bios": {}
#         }
#         total_views = 0
#         total_video_count = 0
#         total_platform_hits = 0

#         # Helper function to update result if data exists and is not None
#         def update_if_present(key: str, value: Union[str, int, float, dict, list], source: str = None):
#             if value is not None and (isinstance(value, (int, float)) or (isinstance(value, str) and value.strip()) or (not isinstance(value, str))):
#                 if key == "views" and source:
#                     result["platform_views"][source] = value
#                     nonlocal total_views
#                     total_views += value if isinstance(value, int) else 0
#                 elif key == "video_count" and source:
#                     result["platform_video_counts"][source] = value
#                     nonlocal total_video_count
#                     total_video_count += value if isinstance(value, int) else 0
#                 elif key == "profile_hits" and source:
#                     result["platform_profile_counts"][source] = value
#                     nonlocal total_platform_hits
#                     total_platform_hits += value if isinstance(value, int) else 0
#                 elif key == "tags":
#                     if isinstance(value, dict):
#                         value = list(value.keys())
#                     if isinstance(value, list):
#                         result[key].extend([tag for tag in value if tag not in result[key]])
#                 elif key == "external_links":
#                     if isinstance(value, list):
#                         result[key].extend([link for link in value if link not in result[key]])
#                 elif key == "bio" and source:
#                     result["bios"][source] = value
#                 elif key in result["appearance"]:
#                     current = result["appearance"][key]
#                     if current is None or current == "" or current == "None":
#                         result["appearance"][key] = value
#                 elif key in result["performances"]:
#                     current = result["performances"][key]
#                     if current is None or current == "" or current == "None":
#                         result["performances"][key] = value
#                 elif key in result["social_media"]:
#                     current = result["social_media"][key]
#                     if current is None or current == "" or current == "None":
#                         result["social_media"][key] = value
#                 else:
#                     current = result.get(key)
#                     if current is None or current == "" or current == "None":
#                         result[key] = value

#         # Freeones API
#         try:
#             freeones_data = fa_api.scrape_model_bio(name)
#             if freeones_data:
#                 for key in ["name", "aliases", "official-website", "feature-dancer", "date-of-birth", "age",
#                            "sexual-orientation", "astrological-sign", "profession", "career-status",
#                            "career-start", "career-end", "date-of-death", "place-of-birth", "nationality",
#                            "image_url", "rank"]:
#                     update_if_present(key.replace("-", "_"), freeones_data.get(key))
#                 for key, value in freeones_data.get("appearence", {}).items():
#                     update_if_present(key.replace("-", "_"), value)
#         except Exception as e:
#             application_logger().log(f"Freeones API error: {str(e)}")

#         # Xhamster API
#         try:
#             xhamster_data = xh_api.scrape_pornstar_information(pornstar_name=name.replace(" ", "-"), page=1)
#             if xhamster_data:
#                 xh_info = xhamster_data["pornstar_info"]
#                 update_if_present("country", xh_info.get("translated_country_name"))
#                 update_if_present("avatar", xh_info.get("avatar"))
#                 update_if_present("subscribers", xh_info.get("subscribers"))
#                 update_if_present("rating", xh_info.get("rating"))
#                 update_if_present("video_count", xh_info.get("video_count"), "xhamster")
#                 update_if_present("views", xh_info.get("views"), "xhamster")
#                 update_if_present("official_website", xh_info.get("fan_club_link"))
#         except Exception as e:
#             application_logger().log(f"Xhamster API error: {str(e)}")

#         # Xvideos API
#         try:
#             xvideos_data = xv_api.scrape_star_info(name)
#             if xvideos_data:
#                 update_if_present("gender", xvideos_data.get("gender"))
#                 update_if_present("age", xvideos_data.get("age"))
#                 update_if_present("country", xvideos_data.get("country"))
#                 update_if_present("profile_hits", int(xvideos_data.get("profile_hits").replace(",", "")), "xvideos")
#                 update_if_present("views", int(xvideos_data.get("total_video_views").replace(",", "")), "xvideos")
#                 update_if_present("signed_up", xvideos_data.get("signed_up"))
#                 update_if_present("last_activity", xvideos_data.get("last_activity"))
#                 update_if_present("image_url", xvideos_data.get("profile_image"))
#                 update_if_present("video_count", len(xvideos_data.get("videos", [])), "xvideos")
#             update_if_present("tags", xvideos_data.get("tags", {}))
#         except Exception as e:
#             application_logger().log(f"Xvideos API error: {str(e)}")

#         # Eporner API
#         try:
#             eporner_data = ep_api.get_model_information(model_name=name)
#             if eporner_data:
#                 bio_info = eporner_data.get("bio_info", {})
#                 stats = bio_info.get("stats", {})
#                 attributes = bio_info.get("attributes", {})
#                 websites = bio_info.get("websites", {})
#                 update_if_present("name", bio_info.get("name"))
#                 update_if_present("subscribers", int(bio_info.get("subscribers").replace(",", "")) if bio_info.get("subscribers") else None)
#                 update_if_present("image_url", bio_info.get("image_url"))
#                 update_if_present("video_count", int(bio_info.get("videos_count").replace(",", "")) if bio_info.get("videos_count") else None, "eporner")
#                 update_if_present("rank", stats.get("rank"))
#                 update_if_present("profile_hits", int(stats.get("profile_views").replace(",", "")) if stats.get("profile_views") else None, "eporner")
#                 update_if_present("views", int(stats.get("video_views").replace(",", "")) if stats.get("video_views") else None, "eporner")
#                 update_if_present("country", attributes.get("country"))
#                 update_if_present("age", attributes.get("age"))
#                 update_if_present("appearance", {"ethnicity": attributes.get("ethnicity")})
#                 update_if_present("eye_color", attributes.get("eye"))
#                 update_if_present("hair_color", attributes.get("hair"))
#                 update_if_present("height", attributes.get("height"))
#                 update_if_present("weight", attributes.get("weight"))
#                 update_if_present("cup", attributes.get("cup"))
#                 if attributes.get("measurements"):
#                     bust, waist, hip = attributes["measurements"].split("-")
#                     update_if_present("bust", bust)
#                     update_if_present("waist", waist)
#                     update_if_present("hip", hip)
#                 update_if_present("official_website", websites.get("official"))
#                 update_if_present("bio", bio_info.get("biography"), "eporner")
#         except Exception as e:
#             application_logger().log(f"Eporner API error: {str(e)}")

#         # Boobpedia API
#         try:
#             boobpedia_data = boobpedia_api.get_performer_details(name)
#             if boobpedia_data:
#                 update_if_present("image_url", boobpedia_data.get("image"))
#                 update_if_present("aliases", boobpedia_data.get("also_known_as"))
#                 born = boobpedia_data.get("born", "")
#                 if born:
#                     date_match = re.search(r"(\w+ \d{1,2}, \d{4})", born)
#                     age_match = re.search(r"age (\d+)", born)
#                     place_match = re.search(r"\)([^()]+)$", born)
#                     if date_match:
#                         update_if_present("date_of_birth", date_match.group(1))
#                     if age_match:
#                         update_if_present("age", age_match.group(1))
#                     if place_match:
#                         update_if_present("place_of_birth", place_match.group(1).strip())
#                 years_active = boobpedia_data.get("years_active", "")
#                 if years_active:
#                     start_end = re.split(r"\s*-\s*", years_active)
#                     update_if_present("career_start", start_end[0].strip())
#                     if len(start_end) > 1:
#                         update_if_present("career_end", start_end[1].strip())
#                 update_if_present("ethnicity", boobpedia_data.get("ethnicity"))
#                 update_if_present("nationality", boobpedia_data.get("nationality"))
#                 measurements = boobpedia_data.get("measurements", "")
#                 if measurements:
#                     parts = re.split(r"\s", measurements)[0]
#                     if "-" in parts:
#                         bust, waist, hip = parts.split("-")
#                         update_if_present("bust", bust)
#                         update_if_present("waist", waist)
#                         update_if_present("hip", hip)
#                 update_if_present("bra", boobpedia_data.get("bra/cup_size"))
#                 update_if_present("boobs", boobpedia_data.get("boobs"))
#                 update_if_present("height", boobpedia_data.get("height"))
#                 update_if_present("weight", boobpedia_data.get("weight"))
#                 update_if_present("body_type", boobpedia_data.get("body_type"))
#                 update_if_present("eye_color", boobpedia_data.get("eye_color"))
#                 hair = boobpedia_data.get("hair", "")
#                 if hair:
#                     hair_parts = hair.split(",")
#                     update_if_present("hair_color", hair_parts[0].strip() if hair_parts else None)
#                 update_if_present("underarm_hair", boobpedia_data.get("underarm_hair"))
#                 update_if_present("pubic_hair", boobpedia_data.get("pubic_hair"))
#                 update_if_present("shown", boobpedia_data.get("shown"))
#                 update_if_present("solo", boobpedia_data.get("solo"))
#                 update_if_present("girl_girl", boobpedia_data.get("girl/girl"))
#                 update_if_present("boy_girl", boobpedia_data.get("boy/girl"))
#                 update_if_present("youtube", boobpedia_data.get(""))
#                 update_if_present("instagram", boobpedia_data.get("instagram"))
#                 update_if_present("tiktok", boobpedia_data.get("tiktok"))
#                 update_if_present("twitch", boobpedia_data.get("twitch"))
#                 update_if_present("x", boobpedia_data.get("x"))
#                 update_if_present("external_links", boobpedia_data.get("external_links", []))
#                 # Assuming bio might be added or parsed; if not present, skip or parse from other fields if needed
#                 if "bio" in boobpedia_data and boobpedia_data["bio"]:
#                     update_if_present("bio", boobpedia_data.get("bio"), "boobpedia")
#         except Exception as e:
#             application_logger().log(f"Boobpedia API error: {str(e)}")

#         # Set total views and video count
#         if total_views > 0:
#             result["total_views"] = total_views
#         if total_video_count > 0:
#             result["total_video_count"] = total_video_count
#         if total_platform_hits > 0:
#             result["total_platform_hits"] = total_platform_hits

#         # If no data was found from any source
#         if result.get("name") is None:
#             raise HTTPException(status_code=404, detail="Pornstar not found")

#         set_cache(config.INFORMATION_CACHE, cache_key, result)
#         return result

#     except HTTPException:
#         raise
#     except Exception as exc:
#         log_endpoint_error(application_logger(), exc, request)
#         raise HTTPException(status_code=404, detail='Pornstar not found')