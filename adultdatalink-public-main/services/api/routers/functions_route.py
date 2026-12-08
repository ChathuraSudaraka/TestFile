from core import config
from functions import *
from database import *
from dependencies import verify_api_key, application_logger


router = APIRouter(
    prefix="/functions",
    tags=["functions"],
    responses={404: {"description": "Not found"}}
)

async def get_file_metadata(url: str, max_retries: int = 3) -> Dict[str, Union[str, int]]:
    """
    Fetch file metadata (size, content type) for an MP4 URL using a proxy and custom headers.
    
    Args:
        url (str): The MP4 file URL.
        max_retries (int): Maximum number of retries for proxy failures.
        
    Returns:
        Dict: Metadata with content_type, content_length, and filename.
    """
    proxy = None
    for attempt in range(max_retries):
        try:
            proxy = get_random_proxy(config.PROXIES_FILE, ssl=False)
            async with aiohttp.ClientSession() as session:
                async with session.head(
                    url,
                    headers=config.HEADERS,
                    proxy=proxy['proxy'],
                    allow_redirects=True,
                    timeout=5
                ) as resp:
                    if resp.status != 200:
                        raise HTTPException(status_code=400, detail="Invalid or inaccessible MP4 URL")
                    
                    content_type = resp.headers.get("Content-Type", "")
                    content_length = int(resp.headers.get("Content-Length", 0))
                    
                    # Extract filename from URL or Content-Disposition
                    filename = None
                    disposition = resp.headers.get("Content-Disposition", "")
                    if "filename=" in disposition:
                        filename = disposition.split("filename=")[-1].strip('"')
                    else:
                        parsed_url = urlparse(url)
                        filename = parsed_url.path.split("/")[-1] or "video.mp4"
                    
                    return {
                        "content_type": content_type,
                        "content_length": content_length,
                        "filename": filename
                    }
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.log(
                f"Attempt {attempt + 1}/{max_retries} failed for {url} with proxy {proxy['proxy'] if proxy else 'none'}: {str(e)}",
                severity="warning"
            )
            if attempt == max_retries - 1:
                raise HTTPException(status_code=400, detail="Failed to validate MP4 URL after retries")
            continue

async def stream_mp4(url: str, headers: Dict = None, range_header: str = None, max_retries: int = 3) -> StreamingResponse:
    """
    Stream an MP4 file from the given URL with support for range requests, using a proxy and custom headers.
    
    Args:
        url (str): The MP4 file URL.
        headers (Dict, optional): Additional headers to merge with config.HEADERS.
        range_header (str, optional): HTTP Range header for partial content.
        max_retries (int): Maximum number of retries for proxy failures.
        
    Returns:
        StreamingResponse: A streaming response for the client.
    """
    async def stream_generator(proxy_url: str):
        try:
            async with aiohttp.ClientSession() as session:
                request_headers = {**config.HEADERS, **(headers or {})}
                if range_header:
                    request_headers["Range"] = range_header
                
                async with session.get(
                    url,
                    headers=request_headers,
                    proxy=proxy_url,
                    timeout=30
                ) as resp:
                    if resp.status not in (200, 206):
                        logger.log(f"Failed to stream {url}: HTTP {resp.status}", severity="error")
                        raise HTTPException(status_code=400, detail="Failed to stream MP4 file")
                    
                    chunk_size = 1024 * 1024  # 1MB chunks
                    while True:
                        chunk = await resp.content.read(chunk_size)
                        if not chunk:
                            break
                        yield chunk
                    logger.log(f"Completed streaming {url}", severity="info")
                        
        except aiohttp.ClientError as e:
            raise HTTPException(status_code=502, detail="Error streaming MP4 file")
        except asyncio.TimeoutError:
            logger.log(f"Timeout streaming {url}", severity="error")
            raise HTTPException(status_code=504, detail="Streaming timed out")
        except Exception as e:
            logger.log(f"Unexpected streaming error for {url}: {str(e)}", severity="error")
            raise HTTPException(status_code=500, detail="Internal streaming error")

    try:
        # Fetch metadata
        metadata = await get_file_metadata(url, max_retries)
        
        # Prepare response headers
        response_headers = {
            "Content-Type": metadata["content_type"] or "video/mp4",
            "Content-Disposition": f'attachment; filename="{metadata["filename"]}"',
            "Accept-Ranges": "bytes"
        }
        
        # Select proxy for streaming
        proxy = None
        for attempt in range(max_retries):
            try:
                proxy = get_random_proxy(config.PROXIES_FILE, ssl=False)
                # Test proxy connectivity
                async with aiohttp.ClientSession() as session:
                    async with session.head(
                        url,
                        headers=config.HEADERS,
                        proxy=proxy['proxy'],
                        timeout=5
                    ) as resp:
                        if resp.status in (200, 206):
                            break
                # If head request fails, try another proxy
                logger.log(
                    f"Proxy {proxy['proxy']} failed connectivity test for {url}, retrying...",
                    severity="warning"
                )
                if attempt == max_retries - 1:
                    raise HTTPException(status_code=502, detail="No working proxies available")
                continue
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                logger.log(
                    f"Attempt {attempt + 1}/{max_retries} failed for proxy {proxy['proxy'] if proxy else 'none'}: {str(e)}",
                    severity="warning"
                )
                if attempt == max_retries - 1:
                    raise HTTPException(status_code=502, detail="No working proxies available")
                continue
        
        # Handle range requests
        if range_header:
            match = re.match(r"bytes=(\d+)-(\d*)", range_header)
            if match:
                start = int(match.group(1))
                end = int(match.group(2)) if match.group(2) else metadata["content_length"] - 1
                if start >= metadata["content_length"] or end >= metadata["content_length"]:
                    raise HTTPException(
                        status_code=416,
                        detail="Range not satisfiable"
                    )
                response_headers["Content-Range"] = f"bytes {start}-{end}/{metadata['content_length']}"
                response_headers["Content-Length"] = str(end - start + 1)
                return StreamingResponse(
                    stream_generator(proxy['proxy']),
                    status_code=206,
                    headers=response_headers
                )
        
        # Full file streaming
        if metadata["content_length"]:
            response_headers["Content-Length"] = str(metadata["content_length"])
        
        return StreamingResponse(
            stream_generator(proxy['proxy']),
            status_code=200,
            headers=response_headers
        )
    
    except HTTPException as exc:
        raise exc
    except Exception as e:
        logger.log(f"Unexpected error in stream_mp4 for {url}: {str(e)}", severity="error")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get(
    "/download-video",
    summary="Stream an MP4 file as a download",
    description="Streams an MP4 file from a provided URL directly to the client as a download. Requires API key authentication.",
    responses={
        200: {
            "description": "Successful streaming of the MP4 file",
            "content": {
                "video/mp4": {
                    "example": "Binary MP4 content streamed to client"
                }
            },
            "headers": {
                "Content-Type": {"description": "Media type", "example": "video/mp4"},
                "Content-Disposition": {"description": "Download filename", "example": 'attachment; filename="video.mp4"'},
                "Content-Length": {"description": "File size in bytes", "example": "123456789"},
                "Accept-Ranges": {"description": "Supports byte ranges", "example": "bytes"}
            }
        },
        206: {
            "description": "Partial content for range request",
            "content": {"video/mp4": {}},
            "headers": {
                "Content-Type": {"example": "video/mp4"},
                "Content-Disposition": {"example": 'attachment; filename="video.mp4"'},
                "Content-Range": {"example": "bytes 0-999999/123456789"},
                "Content-Length": {"example": "1000000"},
                "Accept-Ranges": {"example": "bytes"}
            }
        },
        400: {
            "description": "Invalid or inaccessible MP4 URL",
            "content": {
                "application/json": {"example": {"detail": "Invalid or inaccessible MP4 URL"}}
            }
        },
        401: {
            "description": "Unauthorized access",
            "content": {
                "application/json": {"example": {"detail": "Invalid or missing API key"}}
            }
        },
        416: {
            "description": "Range not satisfiable",
            "content": {
                "application/json": {"example": {"detail": "Range not satisfiable"}}
            }
        },
        429: {
            "description": "Too many requests",
            "content": {
                "application/json": {"example": {"detail": "Rate limit exceeded"}}
            }
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {"example": {"detail": "Internal server error"}}
            }
        }
    }
)
async def stream_mp4_download(
    request: Request,
    mp4_url: str = Query(...),
    token: str = Depends(verify_api_key),
) -> StreamingResponse:
    # Validate MP4 content type
    if not mp4_url.lower().endswith(".mp4"):
        logger.log(f"Invalid file extension for URL: {mp4_url}", severity="warning")
        raise HTTPException(status_code=400, detail="URL must point to an MP4 file")

    # Get range header if present
    range_header = request.headers.get("Range")

    try:
        # Stream the MP4 file
        return await stream_mp4(str(mp4_url), range_header=range_header)
    
    except HTTPException as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise exc

    except Exception as exc:
        log_endpoint_error(application_logger(), exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to stream MP4: {str(exc)}")

@router.get("/stream-video")
async def stream_video(url: str):
    if not url.endswith('.mp4'):
        raise HTTPException(status_code=400, detail="URL must point to an MP4 file")

    # Create an async HTTP client
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, follow_redirects=True, timeout=30.0)
            
            # Check if the request was successful
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Failed to fetch video")

            # Get content type
            content_type = response.headers.get('content-type', 'video/mp4')

            # Stream the response to the client
            async def stream_content():
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    yield chunk

            return StreamingResponse(
                stream_content(),
                media_type=content_type,
                headers={
                    "Content-Disposition": "inline",
                    "Accept-Ranges": "bytes"
                }
            )

        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Error fetching video: {str(e)}")
