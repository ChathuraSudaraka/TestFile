from fastapi import Depends, FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.openapi.utils import get_openapi
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles

from internal import admin
from routers import (
    functions_route, 
    reddit_route, 
    pornstar_calculation_route, 
    scraper_route, 
    companies_route,
    annotation_route,
    keywords_route,
    machine_learning_route,
    tasks_route
)

from core import config
from functions import *
from database.db_manager import db_manager, db_dependency


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ALLOWED_ORIGINS,
    allow_credentials="*" not in config.CORS_ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin.router)  
app.include_router(keywords_route.router)  
app.include_router(companies_route.router)  
app.include_router(scraper_route.router)  
app.include_router(reddit_route.router)  
app.include_router(pornstar_calculation_route.router)  
app.include_router(functions_route.router)  
app.include_router(annotation_route.router)
app.include_router(machine_learning_route.router)
app.include_router(tasks_route.router)

logger = Logger(config)

@app.on_event("startup")
async def startup_event():
    await db_manager.create_models()

@app.get("/")
async def root():
    return {'service': config.APP_NAME, 'version': config.VERSION}

@app.get('/robots.txt', response_class=PlainTextResponse, include_in_schema=False)
async def robots():
    data = """User-agent: *\nAllow: /"""
    return data




# START: MIDDLEWARE REQUESTS #
@app.middleware("http")
async def log_middleware(request: Request, call_next):
    # Headers and query strings are not logged: they can carry API keys and tokens
    response = await call_next(request)
    logger.log('request', severity='info', meta_data={
        'method': request.method,
        'path': str(request.url.path),
        'status_code': response.status_code,
    })
    return response
# END: MIDDLEWARE REQUESTS #


# START: DOCUMENTATION #
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=config.APP_NAME,
        version=config.VERSION,
        summary="adultdatalink engine: insight engine, video tools, market-style performer metrics, scraper projects",
        description="",
        routes=app.routes,
    )


    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
# END: DOCUMENTATION #
