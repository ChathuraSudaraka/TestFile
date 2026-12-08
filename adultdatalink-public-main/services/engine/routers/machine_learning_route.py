
from core import config
from functions import *
from database import *

logger = Logger(config)
router = APIRouter(
    prefix="/machine-learning",
    tags=["machine-learning"],
    responses={404: {"description": "Not found"}}
)

user_cache = TTLCache(maxsize=10000, ttl=86400)

user_interaction_data = defaultdict(lambda: {
    "searches": [],
    "likes": [],
    "watch_history": [],
    "tags": set(),
    "metadata": {},
    "fetish_scores": defaultdict(float)
})

BASE_API_URL = config.API_BASE_URL + "/eporner/search"
MAX_FETISHES_TO_QUERY = 3
RESULTS_PER_FETISH = 10  

class SearchQuery(BaseModel):
    query: str = Field(default="all", description="Search query string")
    page: int = Field(default=1, ge=1, description="Page number for pagination")
    gay: bool = Field(default=False, description="Include gay content")
    per_page: int = Field(default=30, ge=1, le=100, description="Number of results per page")
    thumbsize: str = Field(default="medium", pattern="^(small|medium|large)$", description="Thumbnail size")
    order: str = Field(default="latest", pattern="^(latest|top-rated|most-viewed)$", description="Sort order")
    lq: int = Field(default=1, ge=0, le=1, description="Low quality video inclusion")

class UserInteractionModel(BaseModel):
    type: str  # "search", "like", "watch"
    value: str
    metadata: Optional[Dict] = None
    datetime: Optional[dt.datetime] = None

def generate_user_key(request: Request) -> str:
    """Generate a unique key for user based on IP and headers"""
    ip = request.client.host
    user_agent = request.headers.get("user-agent", "")
    accept_language = request.headers.get("accept-language", "")
    
    key_string = f"{ip}:{user_agent}:{accept_language}"
    return hashlib.sha256(key_string.encode()).hexdigest()

def update_user_profile(user_key: str, interaction: UserInteractionModel):
    """Update user profile with new interaction data"""
    user_data = user_interaction_data[user_key]
    
    if interaction.type == "search":
        user_data["searches"].append({
            "query": interaction.value,
            "datetime": interaction.datetime or dt.datetime.utcnow(),
            "metadata": interaction.metadata or {}
        })
    elif interaction.type == "like":
        user_data["likes"].append({
            "video_id": interaction.value,
            "datetime": interaction.datetime or dt.datetime.utcnow(),
            "metadata": interaction.metadata or {}
        })
    elif interaction.type == "watch":
        user_data["watch_history"].append({
            "video_id": interaction.value,
            "watch_time": interaction.metadata.get("watch_time", 0) if interaction.metadata else 0,
            "datetime": interaction.datetime or dt.datetime.utcnow()
        })

    if interaction.metadata and "tags" in interaction.metadata:
        user_data["tags"].update(interaction.metadata["tags"])
        for tag in interaction.metadata["tags"]:
            user_data["fetish_scores"][tag] += 1.0
            if interaction.type == "watch":
                watch_time = interaction.metadata.get("watch_time", 0)
                user_data["fetish_scores"][tag] += watch_time * 0.1


def get_personalized_query(user_key: str, original_query: str) -> str:
    """Modify query based on user profile for personalized results"""
    if user_key not in user_interaction_data:
        return original_query
    
    user_data = user_interaction_data[user_key]
    top_tags = sorted(
        user_data["fetish_scores"].items(),
        key=lambda x: x[1],
        reverse=True
    )

    random_top_tags = random.sample(top_tags, min(2, len(top_tags)))
    tag_query = " ".join(tag for tag, _ in random_top_tags)
    return f"{original_query} {tag_query}".strip()


def get_top_fetishes(user_key: str, max_fetishes: int = 3) -> List[str]:
    """Get the user's top fetishes based on fetish_scores."""
    if user_key not in user_interaction_data:
        return []
    
    user_data = user_interaction_data[user_key]
    top_fetishes = sorted(
        user_data["fetish_scores"].items(),
        key=lambda x: x[1],
        reverse=True
    )[:max_fetishes]
    
    return [fetish for fetish, _ in top_fetishes]

def deduplicate_and_rank_videos(videos: List[Dict], user_key: str, max_results: int) -> List[Dict]:
    """Dedu collect videos, remove duplicates, and rank by relevance."""
    # Remove duplicates based on video_id
    unique_videos = {}
    for video in videos:
        video_id = video.get("id")
        if video_id and video_id not in unique_videos:
            unique_videos[video_id] = video
    
    # Convert to list and rank
    result_videos = list(unique_videos.values())
    
    # Rank by fetish score (if tags match user's top fetishes) and recency
    user_data = user_interaction_data.get(user_key, {})
    fetish_scores = user_data.get("fetish_scores", {})
    
    def relevance_score(video):
        score = 0
        video_tags = video.get("tags", [])
        # Boost score based on matching user fetishes
        for tag in video_tags:
            score += fetish_scores.get(tag, 0)
        # Add small recency boost (assuming 'added' is a timestamp)
        added = video.get("added", "")
        if added:
            try:
                added_date = dt.datetime.fromisoformat(added.replace("Z", "+00:00"))
                recency = (dt.datetime.utcnow() - added_date).total_seconds()
                score += 1 / (1 + recency / 86400)  # Normalize recency (less weight for older videos)
            except ValueError:
                pass
        return score
    
    # Sort videos by relevance
    result_videos.sort(key=relevance_score, reverse=True)
    
    # Return up to max_results
    return result_videos[:max_results]


async def get_personalized_video_results(
    user_key: str,
    original_query: str,
    page: int,
    gay: bool,
    per_page: int,
    thumbsize: str,
    order: str,
    lq: int
) -> Dict:
    """
    Fetch personalized video results by querying top fetishes and aggregating results.
    """
    videos = {"videos": [], "total": 0}
    logger.log(f"Processing personalized results for user {user_key}, query: {original_query}", severity="info")

    # Fallback query if all else fails
    fallback_query = "all"  # Broad query to ensure results

    # Handle new user or empty profile
    if user_key not in user_interaction_data:
        result = await fetch_videos_from_source(
            query=original_query or fallback_query,
            page=page,
            gay=gay,
            per_page=per_page,
            thumbsize=thumbsize,
            order=order,
            lq=lq
        )
        return result

    user_data = user_interaction_data[user_key]
    top_fetishes = sorted(
        user_data["fetish_scores"].items(),
        key=lambda x: x[1],
        reverse=True
    )[:MAX_FETISHES_TO_QUERY]

    # If no fetishes and no query, use fallback
    if not top_fetishes and not original_query:
        result = await fetch_videos_from_source(
            query=fallback_query,
            page=page,
            gay=gay,
            per_page=per_page,
            thumbsize=thumbsize,
            order=order,
            lq=lq
        )
        return result

    # Fetch videos for original query and top fetishes
    tasks = []
    queries = []
    if original_query and original_query != "all":
        tasks.append(fetch_videos_from_source(
            query=original_query,
            page=page,
            gay=gay,
            per_page=RESULTS_PER_FETISH,
            thumbsize=thumbsize,
            order=order,
            lq=lq
        ))
        queries.append(original_query)
    for fetish, score in top_fetishes:
        tasks.append(fetch_videos_from_source(
            query=fetish,
            page=page,
            gay=gay,
            per_page=RESULTS_PER_FETISH,
            thumbsize=thumbsize,
            order=order,
            lq=lq
        ))
        queries.append(fetish)

    # Execute API calls concurrently
    results = await asyncio.gather(*tasks, return_exceptions=True)
    logger.log(f"Queried {queries}, got {len(results)} results", severity="info")

    # Aggregate results
    video_dict: Dict[str, Dict] = {}
    tag_scores: Dict[str, float] = user_data["fetish_scores"]
    total_videos = 0

    for query, result in zip(queries, results):
        if isinstance(result, Exception):
            logger.log(f"Failed query {query}: {result}", severity="warning")
            continue
        videos_fetched = result.get("videos", [])
        total_videos += len(videos_fetched)
        for video in videos_fetched:
            video_id = video.get("id")
            if not video_id:
                continue
            if video_id not in video_dict:
                video_tags = set(video.get("keywords", []))
                relevance_score = sum(tag_scores.get(tag, 0) for tag in video_tags)
                video["relevance_score"] = relevance_score
                video_dict[video_id] = video

    # Fallback if no videos are found
    if not video_dict:
        logger.log("No videos found, trying fallback query", severity="warning")
        fallback_result = await fetch_videos_from_source(
            query=fallback_query,
            page=page,
            gay=gay,
            per_page=per_page,
            thumbsize=thumbsize,
            order=order,
            lq=lq
        )
        for video in fallback_result.get("videos", []):
            video_id = video.get("id")
            if video_id and video_id not in video_dict:
                video["relevance_score"] = 0  # Lower score for fallback
                video_dict[video_id] = video

    # Convert to list and sort
    all_videos = list(video_dict.values())
    all_videos.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)

    # Apply pagination
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_videos = all_videos[start_idx:end_idx]

    # Update user profile with tags
    video_tags: Set[str] = set()
    for video in paginated_videos:
        video_tags.update(video.get("tags", []))
    if video_tags:
        update_user_profile(user_key, UserInteractionModel(
            type="search",
            value=original_query,
            metadata={"tags": list(video_tags)},
            datetime=dt.datetime.utcnow()
        ))

    videos["videos"] = paginated_videos
    videos["total"] = len(all_videos)
    return videos

async def fetch_videos_from_source(
    query: str,
    page: int,
    gay: bool,
    per_page: int = 30,
    thumbsize: str = "medium",
    order: str = "latest",
    lq: int = 1
) -> Dict:
    """Fetch videos from eporner via the adultdatalink scraper API"""
    async with httpx.AsyncClient() as client:
        params = {
            "query": query,
            "per_page": per_page,
            "page": page,
            "thumbsize": thumbsize,
            "order": order,
            "gay": 1 if gay else 0,
            "lq": lq,
            "search_format": "json"
        }
        url = f"{BASE_API_URL}?{urllib.parse.urlencode(params)}"


        try:
            response = await client.get(url, headers=config.API_HEADERS)
            response.raise_for_status()
            data = response.json()
            # Process keywords into tags, filtering out invalid ones
            for video in data.get("videos", []):
                if video.get("keywords"):
                    tags = [tag.strip() for tag in video["keywords"].split(",") if tag.strip() and not tag.startswith(("35161", "Fl164", "V 14"))]
                    video["tags"] = tags if tags else []
            return data
        except httpx.HTTPStatusError as e:
            logger.log(e, severity="error")
            raise HTTPException(status_code=e.response.status_code, detail=f"Error fetching videos {e}")
        except Exception as e:
            logger.log(e, severity="error")
            raise HTTPException(status_code=500, detail=f"Internal server error {e}")


@router.post("/search")
async def search_videos(
    search: SearchQuery,
    request: Request,
    session: AsyncSession = Depends(db_dependency)
):
    """Search videos with personalized results based on top fetishes."""
    user_key = generate_user_key(request)
    
    # Store search interaction
    interaction = UserInteractionModel(
        type="search",
        value=search.query,
        metadata={
            "page": search.page,
            "gay": search.gay,
            "per_page": search.per_page,
            "thumbsize": search.thumbsize,
            "order": search.order,
            "lq": search.lq
        },
        datetime=dt.datetime.utcnow()
    )
    update_user_profile(user_key, interaction)
    
    cache_key = f"{user_key}:{search.query}:{search.page}:{search.gay}:{search.per_page}:{search.thumbsize}:{search.order}:{search.lq}"
    if cache_key in user_cache:
        return user_cache[cache_key]
    
    try:
        top_fetishes = get_top_fetishes(user_key, max_fetishes=3)
        all_videos = []
        
        if not top_fetishes:
            result = await fetch_videos_from_source(
                query=search.query,
                page=search.page,
                gay=search.gay,
                per_page=search.per_page,
                thumbsize=search.thumbsize,
                order=search.order,
                lq=search.lq
            )
            all_videos.extend(result.get("videos", []))
        else:
            per_fetish = max(1, search.per_page // len(top_fetishes))
            for fetish in top_fetishes:
                result = await fetch_videos_from_source(
                    query=fetish,
                    page=search.page,
                    gay=search.gay,
                    per_page=per_fetish,
                    thumbsize=search.thumbsize,
                    order=search.order,
                    lq=search.lq
                )
                all_videos.extend(result.get("videos", []))
        
        videos = deduplicate_and_rank_videos(all_videos, user_key, search.per_page)
        
        response = {
            "videos": videos,
            "total": len(videos),
            "page": search.page,
            "per_page": search.per_page
        }
        
        # Cache the result
        user_cache[cache_key] = response
        
        # Update user profile with tags from results
        video_tags = set()
        for video in videos:
            if video.get("tags"):
                video_tags.update(video["tags"])
        
        if video_tags:
            update_user_profile(user_key, UserInteractionModel(
                type="search",
                value=search.query,
                metadata={"tags": list(video_tags)}
            ))
        
        return response
    
    except Exception as e:
        logger.log(e, severity="error")
        raise HTTPException(status_code=500, detail=f"Error searching videos {e}")



@router.post("/interaction")
async def track_interaction(
    interaction: UserInteractionModel,
    request: Request,
    session: AsyncSession = Depends(db_dependency)
):
    """Track user interactions (likes, watch time, etc.)"""
    user_key = generate_user_key(request)
    update_user_profile(user_key, interaction)
    return {"status": "success", "message": "Interaction recorded"}

@router.get("/user-profile")
async def get_user_profile(
    request: Request,
    session: AsyncSession = Depends(db_dependency)
):
    """Get user profile data (for debugging or admin purposes)"""
    user_key = generate_user_key(request)
    if user_key not in user_interaction_data:
        return {"status": "new_user", "data": {}}
    
    return {
        "status": "success",
        "data": {
            "searches": user_interaction_data[user_key]["searches"],
            "likes": user_interaction_data[user_key]["likes"],
            "watch_history": user_interaction_data[user_key]["watch_history"],
            "top_tags": sorted(
                user_interaction_data[user_key]["fetish_scores"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
        }
    }