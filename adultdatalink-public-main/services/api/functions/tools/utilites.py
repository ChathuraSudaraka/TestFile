import datetime as dt
import json
import math
import os
import random
import re
import string
import time
import uuid
from functools import lru_cache, wraps
from typing import Annotated, Dict, List, Optional, Union
from urllib.parse import quote, urlparse

import aiohttp
import httpx
import requests
from aiofiles import open as aio_open
import asyncio
from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Path,
    Query,
    Request,
    Response,
    Security,
    status,
    FastAPI
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials, APIKeyQuery
from fastapi.staticfiles import StaticFiles
# from fastapi_limiter import FastAPILimiter
# from fastapi_limiter.depends import RateLimiter
from pydantic import HttpUrl, ValidationError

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

def import_tags(tags_file):
    with open(tags_file, 'r') as file:
        lines = file.readlines()
        lines = [line.strip() for line in lines]
    return lines

def get_random_proxy(proxy_file, ssl=True):
    """Pick a usable proxy from a proxyscrape-format file. Returns {'proxy': None} (direct connection) when none is available."""
    if not proxy_file or not os.path.exists(proxy_file):
        return {'proxy': None}
    with open(proxy_file, 'r') as file:
        proxies = json.load(file)
    # Select elite proxies with uptime > 20% and low timeout (<1000ms)
    candidates = [
        p for p in proxies.get('proxies', [])
        if p.get('alive') and
           p.get('anonymity') == 'elite' and
           p.get('ssl') == False and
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

def filter_string(text: str, phone=False, email_address=False):
    if phone:
        pattern = r'\b(?:\+1\s?)?(?:\d{10}|\d{3}[-.\s]?\d{3}[-.\s]?\d{4}|\(\d{3}\)\s?\d{3}[-.\s]?\d{4}|\d{7})\b'
        matches = re.findall(pattern, text)

        numbers_ = []
        for match in matches:
            cleaned_number = re.sub(r'\D', '', match)
            formatted_number = re.sub(r'(\d{3})(\d{3})(\d{4})', r'\1-\2-\3', cleaned_number)
            numbers_.append(formatted_number)
            
        return numbers_[0]

    elif email_address:
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b'
        emails = re.findall(email_pattern, text)
        return emails[0]

    else:
        return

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

def allowed_file(filename, allowed_extensions):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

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

def parse_views(view_str):
    if isinstance(view_str, (int, float)):
        return float(view_str or 0)

    view_str = str(view_str).lower().replace(",", "").strip()
    
    if not view_str or view_str in ("n/a", "na", "none", ""):
        return None
    multiplier = 1.0
    if "m" in view_str:
        multiplier = 1000000.0
        view_str = view_str.replace("m", "")
    elif "k" in view_str:
        multiplier = 1000.0
        view_str = view_str.replace("k", "")

    try:
        return float(view_str) * multiplier
    except ValueError:
        return None