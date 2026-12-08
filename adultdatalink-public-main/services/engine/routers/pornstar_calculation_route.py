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
    prefix="/pornstar-calculation",
    tags=["pornstar-calculation"],
    responses={404: {"description": "Not found"}}
)


def calculate_weekly_ohlc(historical_data: dict):
    """
    Converts historical data into a weekly OHLC dataset.
    
    :param historical_data: A dictionary with dates as keys and values as data points.
    :return: A list of dictionaries containing OHLC data for each week.
    """
    # Parse the historical data into a list of (date, value) tuples, sorted by date

    parsed_data = [
        (dt.datetime.strptime(date, "%Y-%m-%d"), value)
        for date, value in historical_data.items()
    ]

    parsed_data.sort(key=lambda x: x[0])  # Sort by date

    weekly_data = defaultdict(list)
    for date, value in parsed_data:
        week_start = date - dt.timedelta(days=date.weekday())  # Monday of the week
        weekly_data[week_start].append(value)
    
    ohlc_data = []
    for week_start, values in sorted(weekly_data.items()):
        ohlc_data.append({
            "datetime": week_start.strftime("%Y-%m-%d"),
            "open": values[0],
            "high": max(values),
            "low": min(values),
            "close": values[-1]
        })
    
    return ohlc_data

def clean_model_name(name):
    name = name.strip().lower().replace(' ', '-')
    if not name:
        return None
    
    name_parts = name.split()

    if len(name_parts) == 1:
        return name_parts[0]
    elif len(name_parts) == 2:
        return f"{name_parts[0]} {name_parts[1]}"
    elif len(name_parts) == 3:
        return f"{name_parts[0]} {name_parts[1]} {name_parts[2]}"
    else:
        return None

def parse_int(s: str) -> int:
    try:
        return int(str(s).replace(',', ''))
    except ValueError:
        return 0

async def fetch_pornstar_data(query: str, max_pages: int = 30, timeout: float = 5.0) -> Dict[str, any]:
    """
    Asynchronously fetch pornstar video data from the AdultDataLink API with enhanced httpx error handling.
    
    Args:
        query (str): The search query for the pornstar.
        max_pages (int): Maximum number of pages to fetch (default: 30).
        timeout (float): Request timeout in seconds (default: 10.0).
    
    Returns:
        dict: A dictionary containing 'videos' (list of videos).
    
    Raises:
        HTTPException: For httpx-related errors, invalid JSON, or unexpected response formats.
    """
    try:
        cleaned_query = clean_model_name(query)
        if not cleaned_query:
            raise HTTPException(
                status_code=400,
                detail="Invalid query format: must be a valid name (1-3 parts)"
            )

        all_videos: List[Dict] = []
        url_template = (
            f"{config.API_BASE_URL}/eporner/search"
            f"?query={cleaned_query}&per_page=100&page={{}}&thumbsize=medium"
            f"&order=latest&gay=1&lq=1&search_format=json"
        )

        async with httpx.AsyncClient(timeout=timeout) as client:
            page = 1

            while page <= max_pages:
                try:
                    response = await client.get(url_template.format(page), headers=config.API_HEADERS)
                    response.raise_for_status()  # Raises HTTPStatusError for 4xx/5xx

                    try:
                        data = response.json()
                    except json.JSONDecodeError as e:
                        raise HTTPException(
                            status_code=502,
                            detail=f"Invalid JSON response from API on page {page}: {str(e)}"
                        )

                    videos = data.get('videos', [])
                    if not isinstance(videos, list):
                        raise HTTPException(
                            status_code=502,
                            detail=f"Unexpected 'videos' format on page {page}: expected list, got {type(videos)}"
                        )

                    all_videos.extend(videos)
                    total_pages = data.get('total_pages', 1)
                    if not isinstance(total_pages, int):
                        total_pages = 1

                    if page >= total_pages:
                        break

                    page += 1

                except httpx.HTTPStatusError as e:
                    status_code = e.response.status_code
                    error_detail = e.response.text[:100]
                    if status_code == 400:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Bad request to API on page {page}: invalid query or parameters ({error_detail})"
                        )
                    elif status_code == 429:
                        raise HTTPException(
                            status_code=429,
                            detail="Rate limit exceeded: please try again later"
                        )
                    elif status_code == 403:
                        raise HTTPException(
                            status_code=403,
                            detail="Access forbidden: invalid API credentials or permissions"
                        )
                    elif status_code >= 500:
                        raise HTTPException(
                            status_code=502,
                            detail=f"API server error on page {page}: {status_code} - {error_detail}"
                        )
                    else:
                        raise HTTPException(
                            status_code=status_code,
                            detail=f"HTTP error on page {page}: {status_code} - {error_detail}"
                        )

                except httpx.ConnectError as e:
                    raise HTTPException(
                        status_code=503,
                        detail=f"Failed to connect to API on page {page}: {str(e)}"
                    )
                except httpx.TimeoutException as e:
                    raise HTTPException(
                        status_code=504,
                        detail=f"Request to API timed out on page {page} after {timeout} seconds"
                    )
                except httpx.SSLError as e:
                    raise HTTPException(
                        status_code=502,
                        detail=f"SSL error connecting to API on page {page}: {str(e)}"
                    )
                except httpx.NetworkError as e:
                    raise HTTPException(
                        status_code=503,
                        detail=f"Network error connecting to API on page {page}: {str(e)}"
                    )

        return {'videos': all_videos}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error while fetching data: {str(e)}"
        )


async def fetch_pornstar_performance_data(
    session: AsyncSession,
    pornstar_name: str, 
    max_pages=10
):
    try:
        filtered_pornstar_name = clean_model_name(pornstar_name)
        cache_key = generate_cache_key({
            'route': '/pornstar-calculation/fetch-pornstar-historical-data',
            'pornstar_name': filtered_pornstar_name
        })

        cached_data = get_cache(config.PORNSTAR_CALCULATION_CACHE, config.CACHE_TTL, cache_key)
        if cached_data:
            return cached_data

        api_data = await fetch_pornstar_data(filtered_pornstar_name, max_pages=max_pages)

        if 'error' in api_data.keys():
            return api_data

        historical_revenue = {}
        for video in api_data['videos']:
            views = int(video.get('views', 0) or 0)
            rating = float(video.get('rate', 0.1) or 0.1)
            
            revenue_per_view = 0.002 + math.log1p(rating / 5.0) * (0.05 - 0.002)

            video_revenue = views * revenue_per_view
            video_date = video['added'][:10]
            
            historical_revenue[video_date] = historical_revenue.get(video_date, 0) + video_revenue

        sorted_historical_revenue = dict(
            sorted(historical_revenue.items(), key=lambda x: dt.datetime.strptime(x[0], "%Y-%m-%d"))
        )

        result = await session.execute(
            select(Pornstar).filter(Pornstar.name == filtered_pornstar_name)
        )
        pornstar = result.scalars().first()

        if not pornstar:
            pornstar = Pornstar(
                id=generate_id('uuid'),
                name=filtered_pornstar_name
            )
            session.add(pornstar)
            await session.commit()
            await session.refresh(pornstar)

        for date, revenue in sorted_historical_revenue.items():
            result = await session.execute(
                select(HistoricalRevenue).filter(
                    HistoricalRevenue.pornstar_id == pornstar.id,
                    HistoricalRevenue.revenue_date == dt.datetime.strptime(date, "%Y-%m-%d").date()
                )
            )
            existing_record = result.scalars().first()

            if existing_record:
                existing_record.revenue_amount += Decimal(revenue)
            else:
                new_record = HistoricalRevenue(
                    pornstar_id=pornstar.id,
                    revenue_date=dt.datetime.strptime(date, "%Y-%m-%d").date(),
                    revenue_amount=Decimal(revenue)
                )
                session.add(new_record)

        await session.commit()

        information = {
            'pornstar_name': filtered_pornstar_name,
            'sorted_historical_revenue': sorted_historical_revenue,
            'raw_data': api_data
        }

        set_cache(config.PORNSTAR_CALCULATION_CACHE, cache_key, information)
        return information

    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

async def fetch_url(session: aiohttp.ClientSession, url: str) -> dict:
    async with session.get(url, headers=config.API_HEADERS) as resp:
        if resp.status == 200:
            try:
                return await resp.json()
            except aiohttp.ContentTypeError:
                return {}
        else:
            return {}


@router.get("/fetch-pornstar-ohlc-data")
async def fetch_pornstar_ohlc_data(
    request: Request,
    pornstar_name: str,
    session: AsyncSession = Depends(db_dependency)
):
    try:
        if not pornstar_name:
            raise HTTPException(status_code=400, detail="Model name cannot be empty.")
        
        data = await fetch_pornstar_performance_data(pornstar_name=pornstar_name, max_pages=10, session=session)

        if data["sorted_historical_revenue"]:
            return {
                "pornstar_name": pornstar_name,
                "raw_data": data['sorted_historical_revenue'],
                "ohlc_data": calculate_weekly_ohlc(calculate_trends_over_time(data['sorted_historical_revenue'])),
            }
        else:
            return {
                "pornstar_name": pornstar_name,
                "raw_data": [],
                "ohlc_data": []
            }

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

@router.get("/fetch-pornstar-ohlc-data-index")
async def fetch_pornstar_ohlc_data_index(
    request: Request, 
    time_period: str = "ALL",
    session: AsyncSession = Depends(db_dependency)
):
    try:
        # Fetch all pornstar names
        result = await session.execute(select(Pornstar.name))
        pornstar_names = [row[0] for row in result.fetchall()]

        if not pornstar_names:
            log_endpoint_error(logger, "No pornstar names found in the database.", request)
            raise HTTPException(status_code=404, detail="No pornstar names found.")

        historical_data = {}
        revenue_totals = {}  # Store total revenue per pornstar for weighting
        base_index_value = 1000
        index_values = defaultdict(float)
        total_weighted_performance = []

        date_ranges = {
            "1W": dt.timedelta(weeks=1),
            "1M": dt.timedelta(days=30),
            "3M": dt.timedelta(days=90),
            "6M": dt.timedelta(days=180),
            "YTD":dt.timedelta(days=(dt.datetime.now() - dt.datetime(dt.datetime.now().year, 1, 1)).days),
            "1Y": dt.timedelta(days=365),
            "2Y": dt.timedelta(days=730),
            "5Y": dt.timedelta(days=1825),
            "10Y":dt.timedelta(days=3650),
            "ALL": None
        }

        current_date = dt.datetime.now()

        # Fetch historical revenue for all pornstars
        for pornstar_name in pornstar_names:
            result = await session.execute(
                select(Pornstar).filter(Pornstar.name == pornstar_name)
            )
            pornstar = result.scalars().first()

            if not pornstar:
                continue

            result = await session.execute(
                select(HistoricalRevenue).filter(HistoricalRevenue.pornstar_id == pornstar.id)
            )
            historical_revenues = result.scalars().all()

            if not historical_revenues:
                continue

            # Store revenue data
            pornstar_data = {
                revenue.revenue_date.strftime("%Y-%m-%d"): float(revenue.revenue_amount)
                for revenue in historical_revenues
            }
            historical_data[pornstar_name] = pornstar_data

            # Calculate total revenue for weighting
            total_revenue = sum(float(revenue.revenue_amount) for revenue in historical_revenues)
            revenue_totals[pornstar_name] = total_revenue if total_revenue > 0 else 0.01  # Avoid zero weight

        # Calculate total revenue across all pornstars for normalization
        total_revenue_sum = sum(revenue_totals.values())

        date_range = 7

        # Calculate index values
        for model_name, data in historical_data.items():
            dates = sorted(data.keys(), key=lambda x: dt.datetime.strptime(x, '%Y-%m-%d'))
            if len(dates) < date_range:
                earliest_value = data[dates[0]]
            else:
                earliest_value = sum(data[dates[i]] for i in range(date_range)) / date_range

            # Weight by revenue share
            weight = revenue_totals.get(model_name, 0.01) / total_revenue_sum

            for date, value in data.items():
                date_obj = dt.datetime.strptime(date, '%Y-%m-%d')
                if time_period != "ALL":
                    date_limit = current_date - date_ranges[time_period]
                    if date_obj < date_limit:
                        continue

                normalized_value = (value / earliest_value if earliest_value > 0 else 1) * base_index_value * weight
                index_values[date] += normalized_value
                total_weighted_performance.append(normalized_value)

        final_dates = []
        final_values = []

        for date in sorted(index_values.keys()):
            final_dates.append(date)
            final_values.append(index_values[date])

        sorted_data = dict(sorted(zip(final_dates, final_values), key=lambda x: dt.datetime.strptime(x[0], "%Y-%m-%d")))
        weighted_index_value = (sum(total_weighted_performance) / len(total_weighted_performance)) if total_weighted_performance else base_index_value

        final_values = smooth_stock_values_list(final_values, window_size=date_range)

        return {
            "current_index_value": final_values[-1] if final_values else base_index_value,
            "weighted_index_value": weighted_index_value,
            "index_dates": final_dates,
            "index_values": final_values,
            "ohlc_data": calculate_weekly_ohlc(calculate_trends_over_time(sorted_data, window=date_range)),
        }

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

@router.get("/fetch-pornstar-information")
async def fetch_pornstar_information(
    pornstar_name: str,
    request: Request,
    session: AsyncSession = Depends(db_dependency)
):
    try:
        filtered_pornstar_name = clean_model_name(pornstar_name)
        cache_key = generate_cache_key({
            'route': '/pornstar-calculation/fetch-pornstar-information',
            'pornstar_name': filtered_pornstar_name
        })

        cached_data = get_cache(config.PORNSTAR_CALCULATION_CACHE, config.CACHE_TTL, cache_key)
        if cached_data:
            return cached_data

        async with aiohttp.ClientSession() as http_session:
            tasks = [
                fetch_url(http_session, f"{config.API_BASE_URL}/xhamster/pornstar-information?pornstar_name={urllib.parse.quote(filtered_pornstar_name)}&page=1"),
                fetch_url(http_session, f"{config.API_BASE_URL}/xvideos/pornstar?model_name={urllib.parse.quote(filtered_pornstar_name)}"),
                fetch_url(http_session, f"{config.API_BASE_URL}/pornstar/pornstar-data?name={urllib.parse.quote(filtered_pornstar_name)}"),
                fetch_url(http_session, f"{config.API_BASE_URL}/eporner/model-information?model_name={urllib.parse.quote(filtered_pornstar_name)}"),
            ]
            xhamster, xvideos, porndata, eporner = await asyncio.gather(*tasks)

        # Extract views
        views_by_platform = {
            "xhamster_video_views": parse_int(xhamster.get("pornstar_info", {}).get("views", 0)),
            "xvideos_video_views": parse_int(xvideos.get("total_video_views", 0)),
            "xvideos_profile_hits": parse_int(xvideos.get("profile_hits", 0)),
            "eporner_video_views": parse_int(eporner.get("bio_info", {}).get("stats", {}).get("video_views", 0)),
            "eporner_profile_views": parse_int(eporner.get("bio_info", {}).get("stats", {}).get("profile_views", 0)),
            "eporner_photo_views": parse_int(eporner.get("bio_info", {}).get("stats", {}).get("photo_views", 0)),
        }

        # Extract subscribers
        subs_by_platform = {
            "xhamster_subscribers": parse_int(xhamster.get("pornstar_info", {}).get("subscribers", 0)),
            "eporner_subscribers": parse_int(eporner.get("bio_info", {}).get("stats", {}).get("subscribers", 0)),
        }

        # Calculate aggregated totals
        total_video_views = (
            views_by_platform["xhamster_video_views"] +
            views_by_platform["xvideos_video_views"] +
            views_by_platform["eporner_video_views"]
        )
        total_profile_views = (
            views_by_platform["xvideos_profile_hits"] +
            views_by_platform["eporner_profile_views"]
        )
        total_photo_views = views_by_platform["eporner_photo_views"]
        total_subscribers = sum(subs_by_platform.values())

        # Construct response
        information = {
            "name": porndata.get("name", filtered_pornstar_name),
            "aggregated": {
                "total_video_views": total_video_views,
                "total_profile_views": total_profile_views,
                "total_photo_views": total_photo_views,
                "total_subscribers": total_subscribers,
            },
            "views_by_platform": views_by_platform,
            "subscribers_by_platform": subs_by_platform,
            "platforms": {
                "xhamster": xhamster,
                "xvideos": xvideos,
                "pornstar_data": porndata,
                "eporner": eporner,
            }
        }


        set_cache(config.PORNSTAR_CALCULATION_CACHE, cache_key, information)
        return information

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

@router.post("/update-pornstar-ohlc-data-index")
async def update_pornstar_ohlc_data_index(
    request: Request, 
    background_tasks: BackgroundTasks
):
    try:
        async def update_index_task():
            # Optional seed list (JSON array of names) to extend the names already in the database
            json_names = []
            seed_file = os.path.join(config.DATA_DIR, 'pornstar_names.json')
            if os.path.exists(seed_file):
                async with aio_open(seed_file, mode='r') as file:
                    json_names = json.loads(await file.read())

            # Create a new session for the background task
            async with db_manager.session_factory() as session:
                result = await session.execute(select(Pornstar))
                names = result.scalars().all()
                db_names = [' '.join(star.name.split('-')) for star in names]

                combined_names = list(dict.fromkeys(db_names + [name.lower() for name in json_names]))

                for pornstar_name in combined_names:
                    await fetch_pornstar_performance_data(pornstar_name=pornstar_name, max_pages=80, session=session)
                await session.commit()

        background_tasks.add_task(update_index_task)
        return {'status': 'success', 'message': 'Update task started in the background'}

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

@router.get("/fetch-pornstars")
async def fetch_pornstars(
    request: Request,
    search_query: str = None,
    session: AsyncSession = Depends(db_dependency)
):
    try:
        # Build the base query
        query = select(Pornstar)

        # Apply search filter if search_query is provided
        if search_query:
            search_query = search_query.lower().strip()
            query = query.filter(Pornstar.name.ilike(f"%{search_query}%"))

        # Execute the query
        result = await session.execute(query)
        pornstars = [row[0] for row in result.fetchall()]

        if not pornstars:
            log_endpoint_error(logger, f"No pornstars found for search query: {search_query or 'ALL'}", request)
            raise HTTPException(status_code=404, detail="No pornstars found.")

        response = {
            "pornstars": [
                {
                    "name": pornstar.name.replace("-", " ").title(),
                    "id": pornstar.id,
                } for pornstar in pornstars
            ],
            "count": len(pornstars),
            "search_query": search_query if search_query else "ALL"
        }

        return response

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")
        
@router.get("/fetch-top-50-weekly-gain")
async def fetch_top_50_weekly_gain(
    request: Request,
    session: AsyncSession = Depends(db_dependency)
):
    try:
        def to_camel_case(name: str) -> str:
            return " ".join(word.capitalize() for word in name.split("-"))

        current_date = dt.datetime.now().date()
        last_week_start = current_date - dt.timedelta(days=7)
        prev_week_start = last_week_start - dt.timedelta(days=7)
        prev_week_end = last_week_start - dt.timedelta(days=1)

        # Fetch all pornstar names and IDs
        result = await session.execute(select(Pornstar.id, Pornstar.name))
        pornstars = result.fetchall()
        historical_data = []

        if not pornstars:
            log_endpoint_error(logger, "No pornstar names found in the database.", request)
            logger.warning("No pornstars in database; returning default list.")
            top_50 = [
                {
                    "name": f"Placeholder {i+1}",
                    "7d_percentage_change": 0.0,
                    "7d_revenue": 0.0
                } for i in range(50)
            ]
            return {"top_50_weekly_gains": top_50}

        for pornstar_id, pornstar_name in pornstars:
            # Last 7 days revenue
            result = await session.execute(
                select(func.sum(HistoricalRevenue.revenue_amount)).filter(
                    HistoricalRevenue.pornstar_id == pornstar_id,
                    HistoricalRevenue.revenue_date.between(last_week_start, current_date)
                )
            )
            last_week_revenue = float(result.scalar() or 0)

            # Previous 7 days revenue
            result = await session.execute(
                select(func.sum(HistoricalRevenue.revenue_amount)).filter(
                    HistoricalRevenue.pornstar_id == pornstar_id,
                    HistoricalRevenue.revenue_date.between(prev_week_start, prev_week_end)
                )
            )
            prev_week_revenue = float(result.scalar() or 0)

            # Calculate percentage change (match old.py logic)
            if prev_week_revenue == 0:
                percentage_change = -100.0 if last_week_revenue == 0 else 100.0
            else:
                percentage_change = ((last_week_revenue - prev_week_revenue) / prev_week_revenue) * 100

            historical_data.append({
                "name": to_camel_case(pornstar_name),
                "7d_percentage_change": round(min(max(percentage_change, -100), 100), 2),
                "7d_revenue": float(last_week_revenue)
            })

        # Sort by percentage change, then revenue
        sorted_data = sorted(
            historical_data,
            key=lambda x: (x["7d_percentage_change"], x["7d_revenue"]),
            reverse=True
        )

        # Ensure exactly 50 models
        top_50 = sorted_data[:50]
        if len(top_50) < 50:
            padding = [
                {
                    "name": f"Placeholder {i+1}",
                    "7d_percentage_change": 0.0,
                    "7d_revenue": 0.0
                } for i in range(50 - len(top_50))
            ]
            top_50.extend(padding)
            logger.warning(f"Only {len(sorted_data)} pornstars had data; padded list to 50.")

        return {"top_50_weekly_gains": top_50}

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

@router.get("/fetch-top-50-daily-gain")
async def fetch_top_50_daily_gain(
    request: Request,
    session: AsyncSession = Depends(db_dependency)
):
    try:
        def to_camel_case(name: str) -> str:
            return " ".join(word.capitalize() for word in name.split("-"))

        current_date = dt.datetime.now().date()
        yesterday = current_date - dt.timedelta(days=1)
        day_before_yesterday = yesterday - dt.timedelta(days=1)

        # Fetch all pornstar names and IDs
        result = await session.execute(select(Pornstar.id, Pornstar.name))
        pornstars = result.fetchall()
        historical_data = []

        if not pornstars:
            log_endpoint_error(logger, "No pornstar names found in the database.", request)
            logger.warning("No pornstars in database; returning default list.")
            top_50 = [
                {
                    "name": f"Placeholder {i+1}",
                    "1d_percentage_change": 0.0,
                    "1d_revenue": 0.0
                } for i in range(50)
            ]
            return {"top_50_daily_gains": top_50}

        for pornstar_id, pornstar_name in pornstars:
            # Today's revenue (up to current date)
            result = await session.execute(
                select(func.sum(HistoricalRevenue.revenue_amount)).filter(
                    HistoricalRevenue.pornstar_id == pornstar_id,
                    HistoricalRevenue.revenue_date == current_date
                )
            )
            today_revenue = float(result.scalar() or 0)

            # Yesterday's revenue
            result = await session.execute(
                select(func.sum(HistoricalRevenue.revenue_amount)).filter(
                    HistoricalRevenue.pornstar_id == pornstar_id,
                    HistoricalRevenue.revenue_date == yesterday
                )
            )
            yesterday_revenue = float(result.scalar() or 0)

            # Calculate percentage change
            if yesterday_revenue == 0:
                percentage_change = -100.0 if today_revenue == 0 else 100.0
            else:
                percentage_change = ((today_revenue - yesterday_revenue) / yesterday_revenue) * 100

            historical_data.append({
                "name": to_camel_case(pornstar_name),
                "1d_percentage_change": round(min(max(percentage_change, -100), 100), 2),
                "1d_revenue": float(today_revenue)
            })

        # Sort by percentage change, then revenue
        sorted_data = sorted(
            historical_data,
            key=lambda x: (x["1d_percentage_change"], x["1d_revenue"]),
            reverse=True
        )

        # Ensure exactly 50 models
        top_50 = sorted_data[:50]
        if len(top_50) < 50:
            padding = [
                {
                    "name": f"Placeholder {i+1}",
                    "1d_percentage_change": 0.0,
                    "1d_revenue": 0.0
                } for i in range(50 - len(top_50))
            ]
            top_50.extend(padding)
            logger.warning(f"Only {len(sorted_data)} pornstars had data; padded list to 50.")

        return {"top_50_daily_gains": top_50}

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")

@router.get("/fetch-top-50-latest-gain")
async def fetch_top_50_latest_gain(
    request: Request,
    session: AsyncSession = Depends(db_dependency)
):
    try:
        def to_camel_case(name: str) -> str:
            return " ".join(word.capitalize() for word in name.split("-"))

        # Fetch all pornstar names and IDs
        result = await session.execute(select(Pornstar.id, Pornstar.name))
        pornstars = result.fetchall()
        historical_data = []

        if not pornstars:
            log_endpoint_error(logger, "No pornstar names found in the database.", request)
            logger.warning("No pornstars in database; returning default list.")
            top_50 = [
                {
                    "name": f"Placeholder {i+1}",
                    "latest_percentage_change": 0.0,
                    "latest_revenue": 0.0
                } for i in range(50)
            ]
            return {"top_50_latest_gains": top_50}

        for pornstar_id, pornstar_name in pornstars:
            # Fetch the two most recent revenue records for the pornstar
            result = await session.execute(
                select(HistoricalRevenue.revenue_amount, HistoricalRevenue.revenue_date)
                .filter(HistoricalRevenue.pornstar_id == pornstar_id)
                .order_by(HistoricalRevenue.revenue_date.desc())
                .limit(2)
            )
            recent_records = result.fetchall()

            latest_revenue = 0.0
            previous_revenue = 0.0

            if len(recent_records) == 1:
                # Only one record exists
                latest_revenue = float(recent_records[0].revenue_amount or 0)
            elif len(recent_records) == 2:
                # Two records exist
                latest_revenue = float(recent_records[0].revenue_amount or 0)
                previous_revenue = float(recent_records[1].revenue_amount or 0)

            # Calculate percentage change
            if previous_revenue == 0:
                percentage_change = -100.0 if latest_revenue == 0 else 100.0
            else:
                percentage_change = ((latest_revenue - previous_revenue) / previous_revenue) * 100

            historical_data.append({
                "name": to_camel_case(pornstar_name),
                "latest_percentage_change": round(min(max(percentage_change, -100), 100), 2),
                "latest_revenue": float(latest_revenue)
            })

        # Sort by percentage change, then revenue
        sorted_data = sorted(
            historical_data,
            key=lambda x: (x["latest_percentage_change"], x["latest_revenue"]),
            reverse=True
        )

        # Ensure exactly 50 models
        top_50 = sorted_data[:50]
        if len(top_50) < 50:
            padding = [
                {
                    "name": f"Placeholder {i+1}",
                    "latest_percentage_change": 0.0,
                    "latest_revenue": 0.0
                } for i in range(50 - len(top_50))
            ]
            top_50.extend(padding)
            logger.warning(f"Only {len(sorted_data)} pornstars had data; padded list to 50.")

        return {"top_50_latest_gains": top_50}

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(exc)}")