from .config import *

def check_dirs():
    directories = [ROOT_DIR, DATABASE_DIR, FILES_DIR, LOG_DIR, OUTPUT_DIR, UPLOAD_DIR, DATA_DIR]
    files = [DATABASE, SERVICE_LOG, DATABASE_LOG]

    for item in directories + files:
        if not os.path.exists(item):
            if item in directories:
                os.makedirs(item, exist_ok=True)
            else:
                open(item, 'a').close()

check_dirs()
