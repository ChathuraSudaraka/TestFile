# Standard Library Imports
import asyncio
import datetime as dt
import io
import json
import math
import os
import random
import re
import shutil
import string
import subprocess
import sys
import hashlib
import tempfile
import time
import urllib.parse
import uuid
from collections import defaultdict
from decimal import Decimal
from functools import wraps
from pathlib import Path
from zipfile import ZipFile

# Third-Party Imports
from cachetools import TTLCache
import aiofiles
import aiohttp
import ffmpeg
import httpx
import praw
import requests
from io import BytesIO
from PIL import Image
from werkzeug.utils import secure_filename

# Typing Imports
from typing import Annotated, Any, Dict, List, Optional, Union

# FastAPI Imports
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Security,
    UploadFile,
    WebSocket,
    BackgroundTasks
)
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    RedirectResponse,
    Response,
    StreamingResponse,
)


from sqlalchemy import func, select
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.exc import SQLAlchemyError

# Pydantic Imports
from pydantic import BaseModel, Field


from database import Task

import queue
import logging 
from urllib.parse import urlparse


def get_video_length(input_video):
    result = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', input_video], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return float(result.stdout)

def generate_id(id_type):
    if id_type == 'uuid':
        return str(uuid.uuid4())

    elif id_type == 'string':
        str1 = "".join((random.choice(string.ascii_letters) for _ in range(5)))
        str1 += "".join((random.choice(string.digits) for _ in range(5)))
        sam_list = list(str1)
        random.shuffle(sam_list)
        random_id = "".join(sam_list)
        return random_id

    elif id_type == 'number':
        return random.randint(1, 100000)
    else:
        return None

def object_attributes_to_dict(obj):
    attributes_dict = {}
    for attr_name in dir(obj):
        if not attr_name.startswith('__'):
            if attr_name == 'urls':
                urls_dict = {}
                item = getattr(obj, attr_name)
                for sub_attr_name in dir(item):
                    if not sub_attr_name.startswith('__'):
                        urls_dict[sub_attr_name] = getattr(item, sub_attr_name)

                attributes_dict[attr_name] = urls_dict

            else:
                attributes_dict[attr_name] = getattr(obj, attr_name)

    return attributes_dict

def get_folder_size(start_path):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(start_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)

    return total_size

def convert_file_size(size_bytes):
    if size_bytes == 0:
        return "0B"
    size_name = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return "%s %s" % (s, size_name[i])

def log_endpoint_error(logger, exc, request):
    logger.log(
        message=exc, 
        severity='error', 
        meta_data={
            'method': request.method,
            'path': request.url.path,
            'remote_addr': request.client.host,
            'headers': dict(request.headers)
    })

def parse_log_file(file_path):
    log_entries = []
    
    with open(file_path, 'r') as file:
        for line in file:
            try:
                log_entry = json.loads(line.strip())
                log_entries.append(log_entry)
            except json.JSONDecodeError:
                continue
                
    return log_entries

def generate_hashed_key(params: dict) -> str:
    """Generate a unique hashed key based on parameters."""
    params_str = json.dumps(params, sort_keys=True)
    return hashlib.md5(params_str.encode()).hexdigest()

def clear_file(file_path):
    """
    Clears the contents of the specified file.

    Args:
        file_path (str): The path to the file to be cleared.

    Returns:
        None
    """
    try:
        with open(file_path, 'w') as file:
            pass

        return {'message': f'successfully cleared file {file_path}'}
    except FileNotFoundError:
        return {'error': f"File '{file_path}' does not exist."}
    except PermissionError:
        return {'error': f"Permission denied to clear file '{file_path}'."}
    except Exception as e:
        return {'error': str(e)}

def get_files_in_directory(directory):
    try:
        items = os.listdir(directory)
        files = [item for item in items if os.path.isfile(os.path.join(directory, item))]
        
        return files
    except FileNotFoundError:
        print(f"Directory {directory} not found.")
        return []
    except PermissionError:
        print(f"Permission denied to access {directory}.")
        return []


def clear_directory(directory):
    try:
        shutil.rmtree(directory)
        os.makedirs(directory)
        return {'message': f"Directory {directory} has been cleared."}
    except FileNotFoundError:
        return {'message': f"Directory {directory} not found."}
    except PermissionError:
        return {'message': f"Permission denied to access {directory}."}
    except Exception as e:
        return {'message': f"Error clearing directory {directory}: {e}"}

def get_random_proxy(proxy_file, ssl=True):
    """Pick a usable HTTP proxy from a proxyscrape-format file. Returns {'proxy': None} (direct connection) when none is available."""
    if not proxy_file or not os.path.exists(proxy_file):
        return {'proxy': None}
    with open(proxy_file, 'r') as file:
        proxies = json.load(file)
    # Select elite HTTP proxies with uptime > 20% and low timeout (<1000ms)
    candidates = [
        p for p in proxies.get('proxies', [])
        if p.get('alive') and
           p.get('anonymity') == 'elite' and
           p.get('protocol') in ['http'] and
           p.get('uptime', 0) > 20 and
           p.get('average_timeout', 10**6) < 1000
    ]
    return random.choice(candidates) if candidates else {'proxy': None}

def update_proxy_file(proxy_file):
    url = 'https://api.proxyscrape.com/v3/free-proxy-list/get?request=getproxies&proxy_format=protocolipport&format=json'
    
    try:
        response = requests.get(url)
        proxies = response.json()
        with open(proxy_file, 'w') as file:
            json.dump(proxies, file, indent=4)

        return {"message": f"Proxies have been successfully updated and saved to {proxy_file}"}

    except requests.RequestException as e:
        return {"error": f"An error occurred while fetching the proxies: {e}"}
    except json.JSONDecodeError:
        return {"error": "Failed to decode JSON from the response."}
    except IOError as e:
        return {"error": f"An error occurred while writing to the file: {e}"}


async def set_task(task_id: str, user_id: str, data: dict, session):
    """
    Create a new task in the database.
    
    :param task_id: The unique identifier for the task
    :param data: Dictionary containing task metadata
    :param session dependency
    """
    try:
        task = Task(
            id=task_id,
            user_id=user_id,
            status="started",
            meta_data=data
        )
        
        session.add(task)
        await session.commit()
        await session.refresh(task)

    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail="Database error while setting task")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(exc))

async def get_task(task_id: str, session):
    """
    Retrieve a task by its ID.
    
    :param task_id: The unique identifier for the task
    :param session dependency
    :return: Task object or None if not found
    """
    try:
        result = await session.execute(
            select(Task).filter_by(id=task_id)
        )
        task = result.scalars().first()
        return task
        
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail="Database error while retrieving task")
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unexpected error while retrieving task")

async def update_task(task_id: str, status: str, data: dict, session):
    """
    Update an existing task's status and metadata.
    
    :param task_id: The unique identifier for the task
    :param status: New status for the task
    :param data: Updated metadata dictionary
    :param session dependency
    """
    try:
        result = await session.execute(
            select(Task).filter_by(id=task_id)
        )
        task = result.scalars().first()
        
        if task:
            task.status = status
            task.meta_data = data
            await session.commit()
        else:
            raise HTTPException(status_code=404, detail="Task not found")
        
    except SQLAlchemyError as e:
        await session.rollback()  # Rollback the session in case of error
        raise HTTPException(status_code=500, detail="Database error while updating task")
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unexpected error while updating task")


def sanitize_ffmpeg_output(output: str) -> str:
    """
    Sanitize FFmpeg output by removing sensitive information like file paths.
    """
    # Replace absolute file paths with a placeholder
    path_pattern = r'(/[\w\-./]+/[\w\-./]+\.[\w]+)'
    sanitized_output = re.sub(path_pattern, '[FILE_PATH]', output)
    
    # Optionally, add more patterns to remove other sensitive data
    # Example: Remove specific user-related strings
    user_pattern = r'\b(home/[\w\-]+)\b'
    sanitized_output = re.sub(user_pattern, '[USER_HOME]', sanitized_output)
    
    return sanitized_output

def get_image_filename(image):
    image_data = image.tobytes()
    return hashlib.md5(image_data).hexdigest()[:10]

def validate_mp4_url(media_url: str):
    # Check if the URL contains ".mp4" (case-insensitive) anywhere in the path or query
    if ".mp4" not in media_url.lower():
        raise HTTPException(status_code=400, detail="URL must point to an MP4 file")
    
    # Parse the URL to ensure it's valid
    parsed_url = urlparse(media_url)
    
    # Ensure the URL has a valid scheme and netloc (basic URL structure)
    if not parsed_url.scheme or not parsed_url.netloc:
        raise HTTPException(status_code=400, detail="Invalid URL format")
    
    return True

async def download_image(url: str) -> BytesIO:
    response = requests.get(url, timeout=10)
    if response.status_code != 200:
        raise HTTPException(status_code=400, detail=f"Failed to download image from {url}")
    return BytesIO(response.content)
