from core import config
from functions import *
from database import *
from dependencies import verify_api_key


logger = Logger(config)
router = APIRouter(
    prefix="/functions",
    tags=["functions"],
    responses={404: {"description": "Not found"}}
)

metadata_cache = TTLCache(maxsize=1000, ttl=7200)
NUM_PARTS = 8
proxy_file = config.PROXIES_FILE


class SplitScreenResponseModel(BaseModel):
    status: str
    message: Optional[str] = None
    task_id: Optional[str] = None
    output: Optional[str] = None
    filename: Optional[str] = None
    ffmpeg_output: Optional[str] = None


@router.post("/process-video")
async def process_video(
    request: Request, 
    file: UploadFile = File(...)
):
    if not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="Uploaded file is not a video.")

    unique_id = generate_id('uuid')
    video_path = Path(config.OUTPUT_DIR) / f"{unique_id}_{file.filename}"
    with open(video_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Check the duration of the video using ffmpeg
    try:
        duration = get_video_length(str(video_path))
        if duration > 60:
            os.remove(video_path)
            raise HTTPException(status_code=400, detail="Video duration exceeds 60 seconds.")

    except Exception as exc:
        os.remove(video_path)
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to process video: {str(exc)}")

    # Create a directory to store frames
    frames_dir = Path(config.OUTPUT_DIR) / f"frames_{unique_id}"
    frames_dir.mkdir(parents=True, exist_ok=True)

    # Extract frames using ffmpeg
    try:
        subprocess.run(
            [
                "ffmpeg", "-i", str(video_path), f"{frames_dir}/frame_%04d.jpg"
            ],
            check=True
        )
    except subprocess.CalledProcessError as exc:
        shutil.rmtree(frames_dir)
        os.remove(video_path)
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=500, detail=f"Failed to extract frames: {str(exc)}")

    # Create a zip file of the frames
    zip_path = Path(config.OUTPUT_DIR) / f"frames_{unique_id}.zip"
    with ZipFile(zip_path, "w") as zipf:
        for frame_file in frames_dir.iterdir():
            zipf.write(frame_file, frame_file.name)

    # Cleanup temporary files
    shutil.rmtree(frames_dir)
    os.remove(video_path)

    return {
        "status": "success",
        "filename": zip_path.name,
        "duration": duration,
        "frames_extracted": len(list(frames_dir.glob("*.jpg"))),
    }

@router.post("/generate-split-screen-video", response_model=SplitScreenResponseModel)
async def generate_split_screen(
    request: Request,
    background_tasks: BackgroundTasks,
    video1: UploadFile = File(),
    video2: UploadFile = File(),
    max_length: Optional[int] = Form(None),
    aspect_ratio: Optional[str] = Form("16:9"),
    session: AsyncSession = Depends(db_dependency)
):
    try:
        video1_filename = secure_filename(video1.filename)
        video2_filename = secure_filename(video2.filename)

        video1_path = os.path.join(config.UPLOAD_DIR, video1_filename)
        video2_path = os.path.join(config.UPLOAD_DIR, video2_filename)

        # Ensure upload and output directories exist
        os.makedirs(config.UPLOAD_DIR, exist_ok=True)
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)

        # Save uploaded files
        try:
            async with aiofiles.open(video1_path, "wb") as f1:
                await f1.write(await video1.read())
            async with aiofiles.open(video2_path, "wb") as f2:
                await f2.write(await video2.read())
        except Exception as exc:
            return SplitScreenResponseModel(status="error", message=f"Failed to save videos: {str(exc)}")

        # Validate file size
        max_size = config.MAX_FILE_SIZE * 1024 * 1024
        if os.path.getsize(video1_path) > max_size or os.path.getsize(video2_path) > max_size:
            os.remove(video1_path)
            os.remove(video2_path)
            return SplitScreenResponseModel(status="error", message=f"File size cannot be larger than {config.MAX_FILE_SIZE} MB")

        # Validate video length
        if get_video_length(video1_path) > 30 or get_video_length(video2_path) > 30:
            os.remove(video1_path)
            os.remove(video2_path)
            return SplitScreenResponseModel(status="error", message="Video length cannot be greater than 30 seconds")

        # Generate task ID and set task
        output_filename = f"output_{video1_filename.split('.')[0]}_{video2_filename.split('.')[0]}.mp4"
        output_path = os.path.join(config.OUTPUT_DIR, output_filename)
        task_id = generate_hashed_key({
            'datetime': str(dt.datetime.utcnow()),
            'video1': video1_filename,
            'video2': video2_filename,
            'aspect_ratio': aspect_ratio
        })

        await set_task(
            task_id=task_id,
            user_id=None,
            data={
                'output_filename': output_filename,
                'max_length': max_length,
                'aspect_ratio': aspect_ratio,
                'status': 'processing',
                'progress_percent': 0,
                'estimated_time_left': None,
                'current_time': '00:00:00',
                'total_duration': None,
                'processing_speed': '0x'
            },
            session=session
        )

        async def process_video_task():
            try:
                # Load input videos
                input1 = ffmpeg.input(video1_path)
                input2 = ffmpeg.input(video2_path)

                # Probe for audio and video info
                video1_probe = ffmpeg.probe(video1_path)
                video2_probe = ffmpeg.probe(video2_path)
                has_audio1 = any(stream['codec_type'] == 'audio' for stream in video1_probe['streams'])
                has_audio2 = any(stream['codec_type'] == 'audio' for stream in video2_probe['streams'])

                # Get video stream dimensions and frame rates
                video1_stream = next((s for s in video1_probe['streams'] if s['codec_type'] == 'video'), None)
                video2_stream = next((s for s in video2_probe['streams'] if s['codec_type'] == 'video'), None)
                if not video1_stream or not video2_stream:
                    raise ValueError("One or both inputs lack a video stream")

                w1, h1 = int(video1_stream['width']), int(video1_stream['height'])
                w2, h2 = int(video2_stream['width']), int(video2_stream['height'])
                fps1 = eval(video1_stream.get('r_frame_rate', '30/1'))  # e.g., 60/1 -> 60 FPS
                fps2 = eval(video2_stream.get('r_frame_rate', '30/1'))
                common_h = max(h1, h2)
                common_fps = min(fps1, fps2)  # Use lower FPS to reduce processing

                # Determine total duration (shortest input or max_length)
                duration1 = float(video1_probe['format']['duration'])
                duration2 = float(video2_probe['format']['duration'])
                total_duration = min(duration1, duration2)
                if max_length:
                    total_duration = min(total_duration, max_length)
                total_duration_str = str(dt.timedelta(seconds=int(total_duration)))

                # Update task with total duration
                await update_task(
                    task_id=task_id,
                    status="processing",
                    data={'total_duration': total_duration_str},
                    session=session
                )

                # Log for debugging

                # Prepare video streams: Pad shorter video
                v1 = input1.video
                v2 = input2.video
                if h1 < common_h:
                    v1 = ffmpeg.filter(
                        v1, 'pad',
                        height=common_h,
                        y=f'({common_h} - {h1}) / 2',
                        color='black'
                    )
                if h2 < common_h:
                    v2 = ffmpeg.filter(
                        v2, 'pad',
                        height=common_h,
                        y=f'({common_h} - {h2}) / 2',
                        color='black'
                    )

                # Only apply fps filter if frame rates differ
                if fps1 != fps2:
                    v1 = ffmpeg.filter(v1, 'fps', fps=common_fps)
                    v2 = ffmpeg.filter(v2, 'fps', fps=common_fps)

                # Stack videos horizontally
                video_streams = ffmpeg.filter([v1, v2], 'hstack', inputs=2)

                # Only scale if aspect_ratio is specified
                if aspect_ratio and aspect_ratio != "auto":
                    ar_parts = aspect_ratio.split(':')
                    if len(ar_parts) == 2:
                        try:
                            target_ar = float(ar_parts[0]) / float(ar_parts[1])
                            final_w = int(common_h * target_ar)
                            video_streams = ffmpeg.filter(
                                video_streams, 'scale',
                                w=final_w,
                                h=common_h,
                                force_original_aspect_ratio='decrease',
                                in_range='auto', out_range='tv'
                            )
                        except ValueError:
                            raise ValueError(f"Invalid aspect_ratio: {aspect_ratio}")

                # Prepare output arguments for speed
                output_args = {
                    'vcodec': 'libx264',
                    'preset': 'ultrafast',
                    'crf': '23',
                    'acodec': 'aac',
                    't': max_length if max_length else None,
                    'shortest': None,
                    'threads': '0',
                    'bufsize': '1000k',
                    'maxrate': '1500k',
                    'progress': 'pipe:1',
                    'stats': None
                }

                # Handle audio: Prefer copying one stream or mixing minimally
                if has_audio1 and has_audio2:
                    audio_streams = ffmpeg.filter(
                        [input1.audio, input2.audio], 'amix',
                        inputs=2,
                        duration='shortest',
                        weights='0.5 0.5'
                    )
                elif has_audio1:
                    audio_streams = input1.audio
                    output_args['acodec'] = 'copy'
                elif has_audio2:
                    audio_streams = input2.audio
                    output_args['acodec'] = 'copy'
                else:
                    audio_streams = ffmpeg.input('anullsrc=channel_layout=stereo:sample_rate=44100', format='lavfi').audio

                # Build the FFmpeg command
                output = ffmpeg.output(video_streams, audio_streams, output_path, **output_args)
                cmd = output.get_args()
                cmd = ['ffmpeg', '-y'] + cmd  # Add -y to overwrite output without prompt

                # Run FFmpeg with subprocess to capture progress
                start_time = time.time()
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    universal_newlines=True
                )

                # Progress parsing variables
                last_update_time = time.time()
                current_time_sec = 0.0
                speed = 0.0
                progress_pattern = re.compile(r'time=([\d:.]+)')
                speed_pattern = re.compile(r'speed=([\d.]+)x')

                while True:
                    line = process.stderr.readline()
                    if not line and process.poll() is not None:
                        break
                    if line:
                        # Parse progress
                        time_match = progress_pattern.search(line)
                        speed_match = speed_pattern.search(line)
                        if time_match:
                            time_str = time_match.group(1)
                            try:
                                h, m, s = map(float, time_str.split(':'))
                                current_time_sec = h * 3600 + m * 60 + s
                            except:
                                continue
                        if speed_match:
                            speed = float(speed_match.group(1))

                        # Update task every 1 second
                        if time.time() - last_update_time >= 1.0:
                            if total_duration > 0:
                                progress_percent = min(100, int((current_time_sec / total_duration) * 100))
                                elapsed = time.time() - start_time
                                estimated_left = None
                                if speed > 0:
                                    estimated_total = elapsed / (current_time_sec / total_duration)
                                    estimated_left = max(0, estimated_total - elapsed)
                                estimated_left_str = str(dt.timedelta(seconds=int(estimated_left))) if estimated_left else "Unknown"
                                current_time_str = str(dt.timedelta(seconds=int(current_time_sec)))

                                await update_task(
                                    task_id=task_id,
                                    status="processing",
                                    data={
                                        'progress_percent': progress_percent,
                                        'estimated_time_left': estimated_left_str,
                                        'current_time': current_time_str,
                                        'total_duration': total_duration_str,
                                        'processing_speed': f"{speed:.2f}x"
                                    },
                                    session=session
                                )
                            last_update_time = time.time()

                # Check for FFmpeg errors
                stdout, stderr = process.communicate()
                ffmpeg_output = sanitize_ffmpeg_output((stdout + stderr).strip())
                if process.returncode != 0:
                    await update_task(
                        task_id=task_id,
                        status="failed",
                        data={
                            'message': f"FFmpeg error: {ffmpeg_output}",
                            'ffmpeg_output': ffmpeg_output
                        },
                        session=session
                    )
                    raise Exception(f"FFmpeg failed: {ffmpeg_output}")

                processing_time = time.time() - start_time

                # Success: Update task
                await update_task(
                    task_id=task_id,
                    status="completed",
                    data={
                        'output_filename': output_filename,
                        'download_url': f"/functions/download/{output_filename}",
                        'aspect_ratio': aspect_ratio,
                        'audio_included': has_audio1 or has_audio2,
                        'output_dimensions': f"{w1 + w2}x{common_h}",
                        'ffmpeg_output': ffmpeg_output,
                        'processing_time': f"{processing_time:.2f}s",
                        'progress_percent': 100,
                        'estimated_time_left': '00:00:00'
                    },
                    session=session
                )

            except Exception as exc:
                error_msg = sanitize_ffmpeg_output(str(exc))
                await update_task(
                    task_id=task_id,
                    status="failed",
                    data={
                        'message': f"Processing failed: {error_msg}",
                        'ffmpeg_output': error_msg
                    },
                    session=session
                )
                raise exc

            finally:
                # Clean up
                for path in [video1_path, video2_path]:
                    if os.path.exists(path):
                        try:
                            os.remove(path)
                        except OSError as e:
                            raise HTTPException(
                                status_code=500,
                                detail=f"Failed to clean up {path}: {str(e)}"
                            )

        background_tasks.add_task(process_video_task)
        return SplitScreenResponseModel(status="started", task_id=task_id)

    except HTTPException:
        raise

    except Exception as e:
        log_endpoint_error(logger, f"Unexpected error while processing video: {str(e)}", request)
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error while processing video: {str(e)}"
        )

@router.post("/generate-split-screen-image")
async def generate_split_screen_image(
    image1: str | UploadFile = File(),
    image2: str | UploadFile = File()
):
    # Determine if inputs are URLs or files
    if isinstance(image1, str):
        image1 = Image.open(await download_image(image1))
    else:
        image1 = Image.open(BytesIO(await image1.read()))
    
    if isinstance(image2, str):
        image2 = Image.open(await download_image(image2))
    else:
        image2 = Image.open(BytesIO(await image2.read()))
    
    # Resize images to match heights
    target_height = min(image1.height, image2.height)
    image1 = image1.resize((int(image1.width * (target_height / image1.height)), target_height))
    image2 = image2.resize((int(image2.width * (target_height / image2.height)), target_height))


    # Create split-screen image
    split_width = image1.width + image2.width
    split_image = Image.new("RGB", (split_width, target_height))
    split_image.paste(image1, (0, 0))
    split_image.paste(image2, (image1.width, 0))

    output_filename = f"output_{get_image_filename(image1)}_{get_image_filename(image2)}.jpg"
    output_path = os.path.join(config.OUTPUT_DIR, output_filename)
    split_image.save(output_path)
    
    return SplitScreenResponseModel(status="success", output=output_path, filename=output_filename)

@router.get("/download/{filename}")
async def download_file(
    request: Request, 
    filename: str
):
    try:
        file_path = os.path.join(config.OUTPUT_DIR, filename)

        if not os.path.exists(file_path):
            return {"status": "error", "message": "File not found"}
        
        return FileResponse(file_path, media_type='application/octet-stream', filename=filename)

    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        return {'error': str(exc)}

@router.get("/url-redirect")
def redirect_to_url(
    url: str = Query(..., description="The URL to redirect to"), 
    filename: str = Query(None)
):
    return RedirectResponse(url=url)

@router.get("/html-redirect")
def html_redirect(
    url: str
):
    html = f"""
    <html>
      <head>
        <meta http-equiv="refresh" content="0; url={url}">
      </head>
      <body>
        <p>Redirecting...</p>
        <script>window.location.href="{url}"</script>
      </body>
    </html>
    """
    return HTMLResponse(content=html)

@router.get("/json-redirect")
def redirect_to_json(
    url: str
):
    return {'download_url': url}




async def _stream_video_from_origin(request: Request, media_url: str, origin: str):
    """
    Optimized multi-part streaming with higher parallelism, adaptive retries, and proxy support
    """
    if not validate_mp4_url(media_url.lower()):
        raise HTTPException(status_code=400, detail="URL must point to an MP4 file")

    # Prepare headers with spoofed Origin
    headers = {
        "Origin": origin,
        "Referer": origin + "/" if not origin.endswith("/") else origin,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "identity",
        "Connection": "keep-alive",
    }

    range_header = request.headers.get("Range", "")
    client_config = {
        "timeout": httpx.Timeout(30.0, connect=5.0, read=30.0),
        "limits": httpx.Limits(max_connections=50, max_keepalive_connections=20),
        "http2": True,
        "follow_redirects": True,
        "verify": False,
    }

    try:
        # === METADATA FETCH ===
        cache_key = f"{media_url}:{origin}"
        cached = metadata_cache.get(cache_key)
        if cached:
            content_type, content_length, filename = cached
        else:
            start_time = time.time()
            for attempt in range(3):
                try:
                    async with httpx.AsyncClient(**client_config) as client:
                        response = await client.head(media_url, headers=headers)
                        if response.status_code not in (200, 206):
                            raise HTTPException(status_code=400, detail=f"Failed to fetch video metadata: HTTP {response.status_code}")
                        
                        content_type = response.headers.get("Content-Type", "video/mp4")
                        content_length_str = response.headers.get("Content-Length", "0")
                        content_length = int(content_length_str) if content_length_str else None
                        disposition = response.headers.get("Content-Disposition", "")
                        filename = disposition.split("filename=")[-1].strip('"') if "filename=" in disposition else urllib.parse.urlparse(media_url).path.split("/")[-1] or "video.mp4"

                        metadata_cache[cache_key] = (content_type, content_length, filename)
                        break
                        
                except Exception as e:
                    if attempt == 2:
                        raise HTTPException(status_code=502, detail=f"Metadata fetch failed after 3 attempts: {str(e)}")
                    await asyncio.sleep(0.5)

        # Use multi-part for all files >= 10MB
        NUM_PARTS = 8 if content_length and content_length >= 50 * 1024 * 1024 else 4
        use_single_stream = content_length and content_length < 10 * 1024 * 1024
        effective_parts = 1 if use_single_stream else NUM_PARTS

        # === HEAD REQUEST ===
        if request.method == "HEAD":
            response_headers = {
                "Content-Type": content_type,
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Accept-Ranges": "bytes",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Range",
            }
            if content_length:
                response_headers["Content-Length"] = str(content_length)
            return Response(headers=response_headers, status_code=200)

        # === RANGE PARSING ===
        start = 0
        end = content_length - 1 if content_length else None
        status_code = 200
        
        total_requested_bytes = None
        if range_header and content_length:
            match = re.match(r"bytes=(\d+)-(\d*)", range_header)
            if match:
                start = int(match.group(1))
                end_str = match.group(2)
                end = int(end_str) if end_str else content_length - 1
                if start >= content_length or (end is not None and end >= content_length):
                    raise HTTPException(status_code=416, detail="Range not satisfiable")
                total_requested_bytes = end - start + 1
                status_code = 206
        else:
            total_requested_bytes = content_length

        # === CHUNKED STREAM GENERATOR ===
        async def stream_generator():
            total_streamed = [0]
            start_time = time.time()
            
            if use_single_stream:
                current_pos = start
                for attempt in range(3):
                    try:
                        async with httpx.AsyncClient(**client_config) as client:
                            range_str = f"bytes={current_pos}-" if end is None else f"bytes={current_pos}-{end}"
                            req_headers = {**headers, "Range": range_str}
                            part_start_time = time.time()
                            
                            async with client.stream("GET", media_url, headers=req_headers) as resp:
                                if resp.status_code not in (200, 206):
                                    raise HTTPException(status_code=resp.status_code, detail=f"Stream failed: HTTP {resp.status_code}")
                                
                                bytes_streamed = 0
                                async for chunk in resp.aiter_bytes(chunk_size=4194304):
                                    yield chunk
                                    bytes_streamed += len(chunk)
                                    total_streamed[0] += len(chunk)
                                    if total_streamed[0] % (10 * 1024 * 1024) == 0:
                                        speed = total_streamed[0] / (time.time() - start_time) / 1024 / 1024
                        return
                        
                    except Exception as e:
                        if attempt == 2:
                            raise
                        current_pos += bytes_streamed if 'bytes_streamed' in locals() else 0
                        await asyncio.sleep(0.5)
                        
            else:
                total_size = end - start + 1
                part_size = total_size // NUM_PARTS
                parts = [(start + i * part_size, start + (i + 1) * part_size - 1 if i < NUM_PARTS - 1 else end) for i in range(NUM_PARTS)]
                chunk_queues = {i: asyncio.Queue() for i in range(NUM_PARTS)}
                completed_parts = [0]
                
                async def fetch_part(part_start, part_end, part_idx):
                    current_part_pos = part_start
                    part_streamed = 0
                    for attempt in range(3):
                        try:
                            async with httpx.AsyncClient(**client_config) as client:
                                part_headers = {**headers, "Range": f"bytes={current_part_pos}-{part_end}"}
                                part_start_time = time.time()
                                async with client.stream("GET", media_url, headers=part_headers) as resp:
                                    if resp.status_code not in (200, 206):
                                        raise Exception(f"Part {part_idx} HTTP {resp.status_code}")
                                    async for chunk in resp.aiter_bytes(chunk_size=4194304):
                                        await chunk_queues[part_idx].put(chunk)
                                        part_streamed += len(chunk)
                                        total_streamed[0] += len(chunk)
                                        if total_streamed[0] % (10 * 1024 * 1024) == 0:
                                            speed = total_streamed[0] / (time.time() - start_time) / 1024 / 1024
                                    
                                    await chunk_queues[part_idx].put(None)
                                    completed_parts[0] += 1
                                    return
                                    
                        except Exception as e:
                            if attempt == 2:
                                await chunk_queues[part_idx].put(Exception(f"Failed after 3 attempts: {str(e)}"))
                                raise
                            current_part_pos += part_streamed
                            part_streamed = 0
                            await asyncio.sleep(0.5 * (attempt + 1))
                
                tasks = [asyncio.create_task(fetch_part(p[0], p[1], idx)) for idx, p in enumerate(parts)]
                
                for part_idx in range(NUM_PARTS):
                    while True:
                        try:
                            chunk = await asyncio.wait_for(chunk_queues[part_idx].get(), timeout=20.0)
                            if isinstance(chunk, Exception):
                                raise chunk
                            if chunk is None:
                                break
                            yield chunk
                        except asyncio.TimeoutError:
                            if completed_parts[0] == NUM_PARTS:
                                break
                            raise HTTPException(status_code=504, detail=f"Timeout waiting for part {part_idx}")
                
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        continue 
                
        response_headers = {
            "Content-Type": content_type,
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Accept-Ranges": "bytes",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Range",
        }
        
        if status_code == 206:
            response_headers["Content-Range"] = f"bytes {start}-{end}/{content_length if content_length else '*'}"

        expected_mb = f"{total_requested_bytes / 1024 / 1024:.1f}" if total_requested_bytes else "unknown"
        return StreamingResponse(
            stream_generator(),
            status_code=status_code,
            headers=response_headers,
            media_type=content_type
        )

    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"Error streaming video: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/stream-video-from-origin")
@router.head("/stream-video-from-origin")
async def stream_video_from_origin(request: Request):
    media_url = request.query_params.get("media_url")
    origin = request.query_params.get("origin")
    
    if not media_url or not origin:
        raise HTTPException(status_code=400, detail="Missing media_url or origin")
    
    return await _stream_video_from_origin(request, media_url, origin)



async def _stream_video_local(
    request: Request,
    file_name: str,
    # user_id: str,
):
    """
    Shared logic for GET and HEAD requests to stream a video file from config.MEDIA_DIR_PATH.
    Supports GET for streaming and HEAD for metadata. Supports range requests.
    """
    # Fetch file metadata from database
    file_path = Path(os.path.join(config.OUTPUT_DIR, file_name))

    # Fetch or retrieve cached metadata
    cache_key = generate_hashed_key({"file_name": file_name})
    cached = metadata_cache.get(cache_key)
    if cached:
        content_type, content_length, file_name = cached
    else:
        content_type = "video/mp4"
        content_length = file_path.stat().st_size
        metadata_cache[cache_key] = (content_type, content_length, file_name)

    # Prepare response headers
    response_headers = {
        "Content-Type": content_type,
        "Content-Disposition": f'attachment; filename="{file_name}"',
        "Accept-Ranges": "bytes"
    }

    # Handle HEAD request
    if request.method == "HEAD":
        response_headers["Content-Length"] = str(content_length)
        return Response(headers=response_headers, status_code=200)

    # Handle range requests for GET
    range_header = request.headers.get("Range")
    start = 0
    end = content_length - 1

    if range_header:
        match = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if match:
            start = int(match.group(1))
            end_str = match.group(2)
            end = int(end_str) if end_str else content_length - 1
            if start >= content_length or end >= content_length:
                raise HTTPException(status_code=416, detail="Range not satisfiable")
            response_headers["Content-Range"] = f"bytes {start}-{end}/{content_length}"
            response_headers["Content-Length"] = str(end - start + 1)

    # Async stream from local file
    async def stream_generator():
        with open(file_path, "rb") as f:
            f.seek(start)
            bytes_remaining = end - start + 1 if range_header else content_length
            while bytes_remaining > 0:
                chunk_size = min(131072, bytes_remaining)  # 128KB chunks
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                yield chunk
                bytes_remaining -= len(chunk)
                await asyncio.sleep(0)  # Yield control to event loop

    return StreamingResponse(
        stream_generator(),
        status_code=206 if range_header else 200,
        headers=response_headers
    )

@router.get("/stream-video-from-local")
@router.head("/stream-video-from-local")
async def stream_video_local(
    request: Request,
    file_name: str = Query(..., description="The file_name of the video file to stream"),
    # token: Dict[str, Union[str, int]] = Depends(verify_api_key),
):
    return await _stream_video_local(request, file_name)



async def _stream_hls_from_origin(
    request: Request, 
    media_url: str
):
    """
    Shared logic for GET and HEAD requests to stream an HLS (m3u8) video file from the provided URL with spoofed headers.
    Converts HLS to MP4 on-the-fly for streaming. Does not support range requests.
    """
    # Parse the origin from the media_url automatically
    parsed = urllib.parse.urlparse(media_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    # Prepare headers string for FFmpeg (align with working script)
    headers_str = f"Origin: {origin}\r\nReferer: {origin}/\r\nUser-Agent: Mozilla/5.0\r\n"

    # Guess filename from URL path
    path = parsed.path
    parts = path.split("/")
    if parts[-1].lower().startswith("master.m3u8"):
        filename = parts[-2] + ".mp4" if len(parts) > 1 else "video.mp4"
    else:
        filename = parts[-1].replace(".m3u8", ".mp4")

    content_type = "video/mp4"
    response_headers = {
        "Content-Type": content_type,
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Range",
    }

    # Handle HEAD request (no Content-Length since size is unknown without full download)
    if request.method == "HEAD":
        return Response(headers=response_headers, status_code=200)

    # For GET requests
    if request.headers.get("Range"):
        raise HTTPException(status_code=416, detail="Range requests not supported for HLS streams")

    # Async generator for streaming FFmpeg output
    async def stream_generator():
        cmd = [
            "ffmpeg",
            "-y",
            "-headers", f"Origin: {origin}\r\nReferer: {origin}/\r\nUser-Agent: Mozilla/5.0\r\n",
            "-cookies", "age_verified=1; accessAgeDisclaimerPH=1; accessAgeDisclaimerUK=1; accessPH=1;",
            "-i", media_url,
            "-hls_flags", "keep_query",                
            "-c:v", "copy",
            "-c:a", "copy",
            "-bsf:a", "aac_adtstoasc",
            "-f", "mp4",
            "-movflags", "frag_keyframe+empty_moov",
            "pipe:1"
        ]
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        try:
            while True:
                chunk = await process.stdout.read(131072)  # 128KB chunks
                if not chunk:
                    break
                yield chunk
        finally:
            stderr_output = await process.stderr.read()
            await process.wait()
            if process.returncode != 0:
                error_msg = stderr_output.decode().strip()
                raise RuntimeError(f"FFmpeg failed: {error_msg}")

    try:
        return StreamingResponse(
            stream_generator(),
            status_code=200,
            headers=response_headers
        )
    except Exception as exc:
        log_endpoint_error(logger, exc, request)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")

@router.get("/stream-hls-from-origin")
@router.head("/stream-hls-from-origin")
async def stream_hls_from_origin(request: Request):
    media_url = request.query_params.get("media_url")
    if not media_url:
        raise HTTPException(status_code=400, detail="Missing media_url parameter")
    return await _stream_hls_from_origin(request, media_url)