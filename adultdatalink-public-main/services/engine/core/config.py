import os
from dotenv import load_dotenv

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)

# Optional .env next to the service root; real environment variables take precedence
load_dotenv(os.path.join(ROOT_DIR, '.env'), override=False)


def _env_list(name, default=''):
    return [item.strip() for item in os.getenv(name, default).split(',') if item.strip()]


APP_NAME = os.getenv('APP_NAME', 'adultdatalink-engine')
VERSION = '24.0.2'

DEVELOPMENT = os.getenv('DEVELOPMENT', 'false').lower() == 'true'

DATABASE_DIR = os.path.join(ROOT_DIR, 'database')
DATABASE = os.getenv('DATABASE_PATH', os.path.join(DATABASE_DIR, 'database.db'))

FILES_DIR = os.path.join(DATABASE_DIR, 'files')

OUTPUT_DIR = os.path.join(FILES_DIR, 'output')
UPLOAD_DIR = os.path.join(FILES_DIR, 'upload')
DATA_DIR = os.path.join(FILES_DIR, 'data')
# Optional proxy list (proxyscrape JSON format)
PROXIES_FILE = os.getenv('PROXIES_FILE', os.path.join(DATA_DIR, 'proxies.json'))

LOG_DIR = os.getenv('LOG_DIR', os.path.join(FILES_DIR, 'logs'))
SERVICE_LOG = os.path.join(LOG_DIR, 'service.log')
DATABASE_LOG = os.path.join(LOG_DIR, 'database.log')

# Base URL of the adultdatalink scraper API (services/api)
API_BASE_URL = os.getenv('API_BASE_URL', 'http://127.0.0.1:8000').rstrip('/')
# Key sent to the scraper API when it has API_KEYS set
API_KEY = os.getenv('API_KEY', '')
API_HEADERS = {'X-API-Key': API_KEY} if API_KEY else {}

# Comma-separated keys for engine routes that own per-user data (scraper, tasks); empty means open
# Token for the admin/log endpoints; empty disables them
ADMIN_TOKEN = os.getenv('ADMIN_TOKEN', '')
API_KEYS = _env_list('API_KEYS')
NEWSAPI_KEY = os.getenv('NEWSAPI_KEY', '')

# Reddit script-app credentials, needed only for /reddit routes
CREDENTIALS = {
    'CLIENT_ID': os.getenv('REDDIT_CLIENT_ID', ''),
    'CLIENT_SECRET': os.getenv('REDDIT_CLIENT_SECRET', ''),
    'USERNAME': os.getenv('REDDIT_USERNAME', ''),
    'PASSWORD': os.getenv('REDDIT_PASSWORD', ''),
    'USER_AGENT': os.getenv('REDDIT_USER_AGENT', 'adultdatalink-engine/1.0'),
}


# MAX FILE SIZE FOR DOWNLOADS IN MEGABYTES - MAKE USEFUL
# ADD BETTER CACHING SYSTEMS
MAX_FILE_SIZE = 100

MODEL_STOCK_INFORMATION_CACHE = {}
PORNSTAR_CALCULATION_CACHE = {}
KEYWORD_CALCULATION_CACHE = {}

CACHE_TTL = 3600

CORS_ALLOWED_ORIGINS = _env_list('CORS_ORIGINS', '*')
