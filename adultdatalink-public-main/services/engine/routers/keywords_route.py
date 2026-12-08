from fastapi import (
    APIRouter, HTTPException, UploadFile, File, Form, Request,
    BackgroundTasks, Query, Security, Depends, WebSocket
)
from fastapi.responses import JSONResponse, FileResponse

from core import config
from functions import *
from database import *

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm.attributes import flag_modified


logger = Logger(config)
router = APIRouter(
    prefix="/keywords",
    tags=["keywords"],
    responses={404: {"description": "Not found"}}
)

# -------------------------------------------------
# 1. ENDPOINTS (home / search)
# -------------------------------------------------
HOME_ENDPOINTS = {
    "xhamster": config.API_BASE_URL + "/xhamster/videos?page=1&period=weekly&full_length=false",
    "xvideos": config.API_BASE_URL + "/xvideos/feed?page=0",
    "xnxx": config.API_BASE_URL + "/xnxx/hits?period=month",
    "letsjerktv": config.API_BASE_URL + "/letsjerktv/feed?page=1"
}

SEARCH_ENDPOINTS = {
    "xnxx": config.API_BASE_URL + "/xnxx/search?query={query}&mode=default&period=ever&length=all&quality=all&page={page}",
    "xvideos": config.API_BASE_URL + "/xvideos/search?search_query={query}&page={page}",
    "letsjerktv": config.API_BASE_URL + "/letsjerktv/search?query={query}&page={page}",
    "eporner": config.API_BASE_URL + "/eporner/search?query={query}&per_page=100&page={page}&thumbsize=medium&order=latest&gay=1&lq=1&search_format=json",
    "pornhub": config.API_BASE_URL + "/pornhub/search?q={query}&page={page}",
    "xhamster": config.API_BASE_URL + "/xhamster/search?query={query}&page={page}"
}

# -------------------------------------------------
# 2. REVENUE HELPERS
# -------------------------------------------------
BASE_RPM = 2.0
RATING_MULTIPLIER = 0.5
MAX_RATING = 100.0

def parse_views(views_str: Any) -> int:
    if views_str is None or views_str == "N/A":
        return 0
    s = str(views_str).strip().lower()
    if not s or s == "0":
        return 0
    mult = 1_000_000 if 'm' in s else 1_000 if 'k' in s else 1
    try:
        num = s.replace('k', '').replace('m', '').replace(',', '')
        return int(float(num) * mult)
    except:
        return 0

def parse_rating(rating_str: Any) -> float:
    if not rating_str:
        return 0.0
    s = str(rating_str).strip()
    if '%' in s:
        s = s.replace('%', '')
    try:
        return min(float(s) / 100.0, 1.0)
    except:
        return 0.0

def _parse_duration_sec(value: Any) -> int:
    """Parse duration from int, '61 sec', '5 min', or fallback to 0."""
    if value is None:
        return 0
    s = str(value).strip().lower()
    if not s:
        return 0
    # Handle "61 sec", "5 min", etc.
    if 'sec' in s:
        try:
            return int(float(s.split()[0]))
        except:
            return 0
    elif 'min' in s:
        try:
            mins = float(s.split()[0])
            return int(mins * 60)
        except:
            return 0
    # Handle plain numbers
    try:
        return int(float(s))
    except:
        return 0

def estimate_revenue(views: int, rating: float) -> float:
    rpm = BASE_RPM * (1 + RATING_MULTIPLIER * rating)
    return (views / 1000) * rpm

# -------------------------------------------------
# 3. HTTP FETCHER (async)
# -------------------------------------------------
async def fetch_platform_data(client: httpx.AsyncClient, url: str) -> Any:
    try:
        resp = await client.get(url, timeout=10.0, headers=config.API_HEADERS)
        return resp.json() if resp.status_code == 200 else []
    except Exception as e:
        logger.log(f"fetch_platform_data error {url}: {e}", severity="error")
        return []

# -------------------------------------------------
# 4. EXTRACTORS (sync – NO await)
# -------------------------------------------------
def extract_videos_from_home(platform: str, data: Any) -> list:
    if platform == "xhamster": return data
    if platform == "xvideos": return data
    if platform == "xnxx": return data.get("hits", [])
    if platform == "letsjerktv": return data.get("videos", [])
    return []

def extract_videos_from_search(platform: str, data: Any) -> list:
    if not data or not isinstance(data, (dict, list)):
        return []

    if platform == "xnxx":
        return data.get("results", {}).get("posts", [])
    if platform == "xvideos":
        return data if isinstance(data, list) else []
    if platform == "letsjerktv":
        return data.get("videos", [])
    if platform == "eporner":
        return data.get("videos", [])
    if platform == "pornhub":
        return data.get("videos", [])
    if platform == "xhamster":
        return data.get("videos", [])
    return []
# -------------------------------------------------
# 5. CORE FETCHERS (use gather → no warning)
# -------------------------------------------------
async def fetch_homepage_data() -> Dict[str, list]:
    async with httpx.AsyncClient() as client:
        data: Dict[str, list] = {}
        for platform, url in HOME_ENDPOINTS.items():
            raw = await fetch_platform_data(client, url)
            data[platform] = extract_videos_from_home(platform, raw)
        return data

async def fetch_search_data(query: str, max_pages: int = 3) -> Dict[str, Any]:

    try:
        async with httpx.AsyncClient() as client:
            results: Dict[str, list] = {
                "xnxx": [],
                "xvideos": [],
                "letsjerktv": [],
                "eporner": [],
                "pornhub": [],
                "xhamster": []
            }

            fetch_stats = {
                "total_requests": 0,
                "successful": 0,
                "failed": 0,
                "platforms_attempted": []
            }

            for platform, tmpl in SEARCH_ENDPOINTS.items():
                fetch_stats["platforms_attempted"].append(platform)
                for page in range(1, max_pages + 1):
                    fetch_stats["total_requests"] += 1
                    try:
                        # Safer formatting
                        url = tmpl.format(query=query, page=page)
                        raw = await fetch_platform_data(client, url)
                        videos = extract_videos_from_search(platform, raw)
                        results[platform].extend(videos)
            
                        if videos:
                            fetch_stats["successful"] += 1

                    except KeyError as e:
                        fetch_stats["failed"] += 1
                        logger.log(f"Template KeyError in {platform}: missing {e}", severity="error")
                    except Exception as e:
                        fetch_stats["failed"] += 1
                        logger.log(f"Failed to fetch {platform} page {page}: {e}", severity="error")

            information =  {
                "videos": dict(results),
                "fetch_metadata": {
                    **fetch_stats,
                    "query": query,
                    "max_pages": max_pages,
                    "total_videos_found": sum(len(v) for v in results.values())
                }
            }
            return information

    except Exception as e:
        return {"error": e}
# -------------------------------------------------
# 6. FINANCIAL REPORT – NOW INCLUDES FULL VIDEO ASSETS
# -------------------------------------------------
def compile_financial_report(videos_per_platform: Dict[str, list]) -> Dict:
    try:
        total_views = total_rev = 0.0
        breakdown = {}
        all_assets = []

        for platform, videos in videos_per_platform.items():
            p_views = p_rev = 0.0
            count = len(videos)

            for v in videos:
                # --- SAFE VIEW PARSING ---
                raw_views = v.get("views", "0")
                views = int(float(raw_views)) if isinstance(raw_views, (int, float)) else parse_views(str(raw_views))

                # --- SAFE RATING PARSING ---
                if platform == "xhamster":
                    rating = 0.8
                elif platform == "letsjerktv":
                    rating = parse_rating(v.get("rating", "0%"))
                elif platform == "eporner":
                    rate = v.get("rate", 0)
                    rating = float(rate) / 5.0 if isinstance(rate, (int, float)) else 0.0
                elif platform == "pornhub":
                    rating_val = v.get("rating", 0)
                    rating = float(rating_val) / 100.0 if isinstance(rating_val, (int, float)) else 0.0
                elif platform == "xnxx":
                    rating = parse_rating(v.get("rating", "0%"))
                else:
                    rating = 0.0

                # --- TITLE & URL ---
                title = str(v.get("title") or "Unknown")
                url = str(v.get("url") or "")

                # --- REVENUE ---
                rev = estimate_revenue(views, rating)
                p_views += views
                p_rev += rev

                # --- SAFE DURATION ---
                duration_raw = v.get("length_sec") or v.get("duration") or v.get("length")
                duration_sec = _parse_duration_sec(duration_raw)

                # --- ASSET ---
                all_assets.append({
                    "platform": platform,
                    "title": title,
                    "views": views,
                    "rating": round(rating * 100, 1),
                    "estimated_revenue": round(rev, 4),
                    "url": url,
                    "duration_sec": duration_sec,
                    "added": str(v.get("added", "") or "")[:10]
                })

            total_views += p_views
            total_rev += p_rev
            breakdown[platform] = {
                "video_count": count,
                "total_views": int(p_views),
                "estimated_revenue": round(p_rev, 2),
                "avg_views_per_video": round(p_views / count, 2) if count else 0
            }

        all_assets.sort(key=lambda x: x["estimated_revenue"], reverse=True)

        return {
            "income_statement": {
                "total_views": int(total_views),
                "estimated_revenue": round(total_rev, 2),
                "revenue_per_1000_views": BASE_RPM,
                "effective_rpm": round((total_rev / total_views) * 1000, 2) if total_views else 0
            },
            "balance_sheet": {
                "total_monetizable_value": round(total_rev, 2),
                "platform_equity": breakdown,
                "total_assets": round(total_rev, 2),
                "liabilities": 0,
                "net_worth": round(total_rev, 2),
                "assets": all_assets
            },
            "summary": {
                "total_videos": len(all_assets),
                "platforms_active": len([p for p in breakdown.values() if p["video_count"] > 0]),
                "generated_at": dt.datetime.utcnow().isoformat(),
                "top_asset": all_assets[0] if all_assets else None
            }
        }

    except Exception as e:
        logger.log(f"compile_financial_report failed: {e}", severity="error")
        return {
            "error": "Financial report generation failed",
            "details": str(e),
            "income_statement": {"total_views": 0, "estimated_revenue": 0},
            "balance_sheet": {"assets": []},
            "summary": {"total_videos": 0}
        }
# -------------------------------------------------
# 7. KEYWORD ANALYSIS (kept exactly as you wrote)
# -------------------------------------------------
INDUSTRY_BOOST_WORDS = ["porn", "sex", "adult", "xxx", "nsfw", "hentai", "milf", "teen"]

def clean_keyword(keyword: str) -> str:
    words = keyword.strip().split()
    return "-".join(words[-2:]) if len(words) >= 2 else "-".join(words)

async def fetch_single_keyword_data(query: Optional[str] = None, max_pages: int = 30):
    url = f"{config.API_BASE_URL}/eporner/search?per_page=100&page={{}}&thumbsize=medium&order=latest&gay=1&lq=1&search_format=json"
    if query:
        url = url.replace("&order=latest", f"&query={query}&order=latest")
    all_videos = []
    async with httpx.AsyncClient() as client:
        page = 1
        while page <= max_pages:
            resp = await client.get(url.format(page), headers=config.API_HEADERS)
            if resp.status_code != 200: break
            data = resp.json()
            videos = data.get("videos", [])
            for v in videos:
                v.pop("thumbs", None); v.pop("default_thumb", None); v.pop("embed", None)
            all_videos.extend(videos)
            if page >= data.get("total_pages", 1): break
            page += 1
    return {"videos": all_videos}

async def fetch_keyword_performance_data(session: AsyncSession, keyword: str, max_pages: int = 10):
    # (your exact code – unchanged)
    filtered_keyword = clean_keyword(keyword)
    cache_key = generate_cache_key({
        'route': '/Keyword-calculation/fetch-keyword-historical-data',
        'keyword': filtered_keyword,
        'max_pages': max_pages
    })
    cached = get_cache(config.PORNSTAR_CALCULATION_CACHE, config.CACHE_TTL, cache_key)
    if cached: return cached

    api_data = await fetch_single_keyword_data(filtered_keyword, max_pages=max_pages)
    if "error" in api_data: return api_data

    historical_revenue = {}
    for video in api_data["videos"]:
        views = int(video.get("views", 0) or 0)
        rating = float(video.get("rate", 0.1) or 0.1)
        rev_per_view = 0.002 + math.log1p(rating / 5.0) * (0.05 - 0.002)
        video_revenue = views * rev_per_view
        video_date = video["added"][:10]
        historical_revenue[video_date] = historical_revenue.get(video_date, 0) + video_revenue

    sorted_historical = dict(sorted(historical_revenue.items(),
                                   key=lambda x: dt.datetime.strptime(x[0], "%Y-%m-%d")))

    # DB persistence (unchanged)
    result = await session.execute(select(Keyword).filter(Keyword.name == filtered_keyword))
    kw_record = result.scalars().first()
    if not kw_record:
        kw_record = Keyword(id=generate_id('uuid'), name=filtered_keyword)
        session.add(kw_record); await session.commit(); await session.refresh(kw_record)

    for date, rev in sorted_historical.items():
        r = await session.execute(select(KeywordHistoricalRevenue).filter(
            KeywordHistoricalRevenue.keyword_id == kw_record.id,
            KeywordHistoricalRevenue.revenue_date == dt.datetime.strptime(date, "%Y-%m-%d").date()
        ))
        rec = r.scalars().first()
        if rec:
            rec.revenue_amount += Decimal(rev)
        else:
            session.add(KeywordHistoricalRevenue(
                keyword_id=kw_record.id,
                revenue_date=dt.datetime.strptime(date, "%Y-%m-%d").date(),
                revenue_amount=Decimal(rev)
            ))
    await session.commit()

    info = {
        "keyword": filtered_keyword,
        "sorted_historical_revenue": sorted_historical,
        "raw_data": api_data
    }
    set_cache(config.PORNSTAR_CALCULATION_CACHE, cache_key, info)
    return info

def calculate_weekly_ohlc(historical_data: dict):
    parsed = [(dt.datetime.strptime(d, "%Y-%m-%d"), v) for d, v in historical_data.items()]
    parsed.sort(key=lambda x: x[0])
    weekly = defaultdict(list)
    for date, val in parsed:
        week_start = date - dt.timedelta(days=date.weekday())
        weekly[week_start].append(val)
    out = []
    for ws, vals in sorted(weekly.items()):
        out.append({
            "datetime": ws.strftime("%Y-%m-%d"),
            "open": vals[0],
            "high": max(vals),
            "low": min(vals),
            "close": vals[-1]
        })
    return out

async def analyze_all_keywords(max_pages: int = 10, min_frequency: int = 2, min_phrase_length: int = 2):
    # YOUR EXACT CODE – unchanged (only tiny formatting)
    cache_key = generate_cache_key({
        'route': '/Keyword-calculation/analyze-all-keywords',
        'max_pages': max_pages,
        'min_frequency': min_frequency,
        'min_phrase_length': min_phrase_length
    })
    cached = get_cache(config.KEYWORD_CALCULATION_CACHE, config.CACHE_TTL, cache_key)
    if cached: return cached

    api_data = await fetch_single_keyword_data(max_pages=max_pages)
    if "error" in api_data: return api_data

    keyword_freq = {}
    keyword_views = {}
    keyword_durations = {}
    total_videos = len(api_data["videos"])
    total_views = 0.0

    for video in api_data["videos"]:
        try:
            views = int(video.get("views", 0) or 0)
            duration = int(video.get("length_sec", 0) or 0)
            total_views += views

            title_keywords = extract_keywords(video.get("title"))
            tag_keywords = extract_keywords(video.get("keywords"))
            all_keywords = set(title_keywords).union(tag_keywords)

            for kw in all_keywords:
                if len(kw.split()) >= min_phrase_length:
                    keyword_freq[kw] = keyword_freq.get(kw, 0) + 1
                    keyword_views[kw] = keyword_views.get(kw, 0) + views
                    keyword_durations[kw] = keyword_durations.get(kw, []) + [duration]
        except (ValueError, TypeError) as e:
            logger.log(f"Invalid video data: {e}", severity="warning")
            continue

    mean_views = total_views / total_videos if total_videos else 0.0
    views_variance = sum((int(v.get("views", 0) or 0) - mean_views) ** 2 for v in api_data["videos"]) / total_videos if total_videos else 0.0
    views_std_dev = math.sqrt(views_variance) if views_variance else 1.0

    keyword_stats = []
    for kw in keyword_freq:
        if keyword_freq[kw] < min_frequency or len(kw.split()) < min_phrase_length:
            continue

        phrase_len = len(kw.split())
        freq = keyword_freq[kw]
        tot_views = keyword_views[kw]
        durs = keyword_durations[kw]
        mean_kw = tot_views / freq if freq else 0.0
        avg_dur = sum(durs) / len(durs) / 60.0 if durs else 0.0
        variance_kw = sum((v - mean_kw) ** 2 for v in durs) / freq if freq and durs else 0.0
        std_kw = math.sqrt(variance_kw) if variance_kw else 1.0

        specificity = math.log(freq + 1) / math.log(total_videos + 1)
        consistency = 1.0 / (1.0 + std_kw / mean_kw) if mean_kw else 0.0
        boost = 1.0 + sum(0.5 for w in INDUSTRY_BOOST_WORDS if w in kw.split())
        norm_freq = freq / total_videos if total_videos else 0.0
        log_views = math.log(tot_views + 1)
        length_boost = math.pow(phrase_len, 1.5)
        momentum = (norm_freq * log_views * length_boost * consistency * boost) / (1.0 + specificity)

        keyword_stats.append({
            "keyword": kw,
            "phrase_length": phrase_len,
            "frequency": freq,
            "total_views": tot_views,
            "mean_views": mean_kw,
            "avg_duration_min": avg_dur,
            "standard_deviation": std_kw,
            "specificity_score": specificity,
            "view_consistency": consistency,
            "industry_boost": boost,
            "momentum_score": momentum
        })

    keyword_stats.sort(key=lambda x: x["momentum_score"], reverse=True)

    info = {
        "total_videos_processed": total_videos,
        "total_keywords_found": len(keyword_stats),
        "trending_keywords": keyword_stats[:100],
        "raw_data": api_data
    }
    set_cache(config.KEYWORD_CALCULATION_CACHE, cache_key, info)
    return info

# -------------------------------------------------
# 8. BACKGROUND TASKS (homepage + search)
# -------------------------------------------------
async def run_search_analysis(task_id: str, query: str, max_pages: int, session: AsyncSession):
    try:
        await update_task(task_id, "processing", {"progress": 10, "step": "fetching search results"}, session)
        result = await fetch_search_data(query, max_pages)

        videos_per_platform = result["videos"]
        metadata = result["fetch_metadata"]

        await update_task(task_id, "processing", {"progress": 70, "step": "compiling financial report"}, session)
        report = compile_financial_report(videos_per_platform)

        # Inject fetch metadata
        report["search_metadata"] = metadata

        await update_task(task_id, "completed", {"report": report}, session)
    except Exception as e:
        error_report = {
            "error": str(e),
            "search_metadata": {
                "query": query,
                "max_pages": max_pages,
                "total_requests": 0,
                "successful": 0,
                "failed": 0,
                "total_videos_found": 0
            }
        }
        await update_task(task_id, "failed", {"error": error_report}, session)
# -------------------------------------------------
# 9. NEW: Homepage + Keyword Analysis (combined)
# -------------------------------------------------
async def run_homepage_keyword_analysis(task_id: str, session: AsyncSession,
                                        max_pages: int, min_freq: int, min_len: int):
    try:
        await update_task(task_id, "processing", {"progress": 10, "step": "fetch homepages"}, session)
        data = await fetch_homepage_data()

        # flatten all videos for keyword extraction
        all_videos = []
        for plat_vids in data.values():
            all_videos.extend(plat_vids)

        # build fake api_data dict for reuse of analyze_all_keywords
        fake_api = {"videos": all_videos}
        # temporarily replace global extract_keywords if needed – not required

        await update_task(task_id, "processing", {"progress": 50, "step": "extracting keywords"}, session)

        # reuse your exact keyword logic (but on homepage data)
        keyword_freq = {}
        keyword_views = {}
        keyword_durations = {}
        total_videos = len(all_videos)
        total_views = 0.0

        for video in all_videos:
            try:
                views = int(video.get("views", 0) or 0)
                duration = int(video.get("length_sec", 0) or 0)
                total_views += views

                title_kw = extract_keywords(video.get("title"))
                tag_kw = extract_keywords(video.get("keywords"))
                all_kw = set(title_kw).union(tag_kw)

                for kw in all_kw:
                    if len(kw.split()) >= min_len:
                        keyword_freq[kw] = keyword_freq.get(kw, 0) + 1
                        keyword_views[kw] = keyword_views.get(kw, 0) + views
                        keyword_durations[kw] = keyword_durations.get(kw, []) + [duration]
            except Exception:
                continue

        # ---- stats (same as your original) ----
        mean_views = total_views / total_videos if total_videos else 0.0
        keyword_stats = []
        for kw in keyword_freq:
            if keyword_freq[kw] < min_freq or len(kw.split()) < min_len: continue
            freq = keyword_freq[kw]
            tot_views = keyword_views[kw]
            durs = keyword_durations[kw]
            mean_kw = tot_views / freq if freq else 0.0
            avg_dur = sum(durs) / len(durs) / 60.0 if durs else 0.0
            variance = sum((v - mean_kw) ** 2 for v in durs) / freq if freq and durs else 0.0
            std_kw = math.sqrt(variance) if variance else 1.0

            specificity = math.log(freq + 1) / math.log(total_videos + 1)
            consistency = 1.0 / (1.0 + std_kw / mean_kw) if mean_kw else 0.0
            boost = 1.0 + sum(0.5 for w in INDUSTRY_BOOST_WORDS if w in kw.split())
            norm_freq = freq / total_videos if total_videos else 0.0
            log_views = math.log(tot_views + 1)
            length_boost = math.pow(len(kw.split()), 1.5)
            momentum = (norm_freq * log_views * length_boost * consistency * boost) / (1.0 + specificity)

            keyword_stats.append({
                "keyword": kw,
                "frequency": freq,
                "total_views": tot_views,
                "mean_views": mean_kw,
                "avg_duration_min": avg_dur,
                "momentum_score": momentum
            })

        keyword_stats.sort(key=lambda x: x["momentum_score"], reverse=True)

        await update_task(task_id, "processing", {"progress": 90, "step": "financial report"}, session)

        fin_report = compile_financial_report(data)
        final = {
            "financial_report": fin_report,
            "keyword_analysis": {
                "trending_keywords": keyword_stats[:100]
            }
        }
        await update_task(task_id, "completed", {"report": final}, session)
    except Exception as e:
        await update_task(task_id, "failed", {"error": str(e)}, session)

# -------------------------------------------------
# 10. ROUTES
# -------------------------------------------------
# NEW: homepage + keyword analysis in one go
@router.get("/analyze-keywords")
async def analyze_keywords(
    background_tasks: BackgroundTasks,
    max_pages: int = Query(10, ge=1, le=50),
    min_frequency: int = Query(1, ge=1),
    min_phrase_length: int = Query(1, ge=1, le=6),
    session: AsyncSession = Depends(db_dependency)
):
    task_id = str(uuid.uuid4())
    await set_task(task_id, None, {"type": "homepage_keywords"}, session)
    background_tasks.add_task(
        run_homepage_keyword_analysis,
        task_id, session, max_pages, min_frequency, min_phrase_length
    )
    return {"task_id": task_id, "status": "started"}

@router.get("/keyword-information")
async def keyword_information(
    query: str = Query(..., min_length=1),
    max_pages: int = Query(3, ge=1, le=10),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    session: AsyncSession = Depends(db_dependency)
):
    task_id = str(uuid.uuid4())
    await set_task(task_id, None, {
        "type": "search",
        "query": query,
        "max_pages": max_pages,
        "started_at": dt.datetime.utcnow().isoformat()
    }, session)
    background_tasks.add_task(run_search_analysis, task_id, query, max_pages, session)
    return {
        "task_id": task_id,
        "status": "started",
        "query": query,
        "max_pages": max_pages,
        "tip": "Poll /tasks/{task_id} to get results"
    }


# OLD
@router.get("/fetch-keyword-historical-data")
async def fetch_keyword_historical_data(
    request: Request,
    keyword: str,
    max_pages: int = 10,
    session: AsyncSession = Depends(db_dependency)
):
    try:
        if not keyword:
            raise HTTPException(status_code=400, detail="Keyword cannot be empty.")


        cache_key = generate_cache_key({
            'route': '/keywords/fetch-keyword-historical-data',
            'max_pages': max_pages,
            'keyword': keyword
        })

        cached_data = get_cache(config.KEYWORD_CALCULATION_CACHE, config.CACHE_TTL, cache_key)
        if cached_data:
            return cached_data

        
        data = await fetch_keyword_performance_data(keyword=keyword, max_pages=max_pages, session=session)
        ohlc_data = calculate_weekly_ohlc(calculate_trends_over_time(data['sorted_historical_revenue']))

        total_revenue = sum(data['sorted_historical_revenue'].values())
        weekly_revenues = [item['close'] for item in ohlc_data]  # Use close prices for weekly revenue
        avg_weekly_revenue = sum(weekly_revenues) / len(weekly_revenues) if weekly_revenues else 0
        revenue_volatility = (
            (sum((x - avg_weekly_revenue) ** 2 for x in weekly_revenues) / len(weekly_revenues)) ** 0.5
            if weekly_revenues else 0
        )
        trend_direction = (
            ((weekly_revenues[-1] - weekly_revenues[0]) / weekly_revenues[0] * 100)
            if weekly_revenues and weekly_revenues[0] != 0 else 0
        )
        total_views = sum(int(video.get('views', 0)) for video in data['raw_data']['videos'])
        avg_views_per_video = total_views / len(data['raw_data']['videos']) if data['raw_data']['videos'] else 0
        video_count = len(data['raw_data']['videos'])
        date_range = {
            "start_date": min(data['sorted_historical_revenue'].keys(), default=None),
            "end_date": max(data['sorted_historical_revenue'].keys(), default=None)
        }

        information = {
            "keyword": keyword,
            "ohlc_data": ohlc_data,
            "performance_metrics": {
                "total_revenue": round(float(total_revenue), 2),
                "average_weekly_revenue": round(avg_weekly_revenue, 2),
                "revenue_volatility": round(revenue_volatility, 2),
                "trend_direction_percentage": round(trend_direction, 2),
                "total_views": total_views,
                "average_views_per_video": round(avg_views_per_video, 2),
                "video_count": video_count,
                "date_range": date_range
            }
        }


        set_cache(config.KEYWORD_CALCULATION_CACHE, cache_key, information)
        return information

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

@router.get("/analyze-keywords")
async def analyze_keywords_endpoint(
    request: Request,
    max_pages: int = Query(10, ge=1, le=50),
    min_frequency: int = Query(2, ge=1),
    min_phrase_length: int = Query(2, ge=1, le=6)
):
    """Endpoint to analyze all keywords from fetched eporner videos."""
    try:
        cache_key = generate_cache_key({
            'route': '/keywords/analyze-keywords',
            'max_pages': max_pages,
            'min_frequency': min_frequency,
            'min_phrase_length': min_phrase_length
        })

        cached_data = get_cache(config.KEYWORD_CALCULATION_CACHE, config.CACHE_TTL, cache_key)
        if cached_data:
            return cached_data

        data = await analyze_all_keywords(
            max_pages=max_pages,
            min_frequency=min_frequency,
            min_phrase_length=min_phrase_length
        )

        set_cache(config.KEYWORD_CALCULATION_CACHE, cache_key, data)
        return JSONResponse(content=data)
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")