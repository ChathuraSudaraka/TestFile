import os
from dotenv import load_dotenv
from cachetools import TTLCache

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)

# Optional .env next to the service root; real environment variables take precedence
load_dotenv(os.path.join(ROOT_DIR, '.env'), override=False)


def _env_list(name, default=''):
    return [item.strip() for item in os.getenv(name, default).split(',') if item.strip()]


APP_NAME = os.getenv('APP_NAME', 'adultdatalink-api')
VERSION = '28.4.0'

DEVELOPMENT = os.getenv('DEVELOPMENT', 'false').lower() == 'true'
DATABASE_DIR = os.path.join(ROOT_DIR, 'database')

FILES_DIR = os.path.join(DATABASE_DIR, 'files')
TAGS_FILE = os.path.join(FILES_DIR, 'tags.txt')
# Optional proxy list (proxyscrape JSON format); requests go direct when the file is absent
PROXIES_FILE = os.getenv('PROXIES_FILE', os.path.join(FILES_DIR, 'proxies.json'))

LOG_DIR = os.getenv('LOG_DIR', os.path.join(FILES_DIR, 'logs'))
SERVICE_LOG = os.path.join(LOG_DIR, 'service.log')

# Comma-separated keys accepted by verify_api_key; empty means the API is open
API_KEYS = _env_list('API_KEYS')
# Token for the /admin log endpoints; empty disables them
ADMIN_TOKEN = os.getenv('ADMIN_TOKEN', '')

CREDENTIALS = {
    'RULE34_API_KEY': os.getenv('RULE34_API_KEY', ''),
    'RULE34_USER_ID': os.getenv('RULE34_USER_ID', ''),
}

STATIC_DIR = os.path.join(ROOT_DIR, 'static')
FAVICON = os.path.join(STATIC_DIR, 'adultdatalink.ico')

CACHE_TTL = int(os.getenv('CACHE_TTL', '3600'))
INFORMATION_CACHE = TTLCache(maxsize=1000, ttl=CACHE_TTL)

SENSITIVE_HEADERS = {"authorization", "cookie", "set-cookie"}
CORS_ALLOWED_ORIGINS = _env_list('CORS_ORIGINS', '*')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'X-Forwarded-For': None,
    'Via': None
}

if DEVELOPMENT:
    print(f'[MODE][DEBUG][VERSION][{VERSION}][APP][{APP_NAME}][AUTH][{"on" if API_KEYS else "off"}]')
