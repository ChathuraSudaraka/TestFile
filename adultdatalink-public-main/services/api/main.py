from dependencies import *
from internal import admin
from routers import (
    eporner_route, redgifs_route, pornpics_route, xvideos_route, freeones_route,
    pimpandhost_route, letsjerktv_route, xnxx_route, sexstories_route,
    pornstar_route, pornhub_route, barelist_route, functions_route,
    auntmia_route, erome_route, tnaflix_route, motherless_route, xhamster_route, 
    redtube_route, rule34_route, boobpedia_route, spankbang_route, hqporner_route,
    egooners_route
)

from core import config
from functions import *

app = FastAPI()

app.include_router(admin.router)
app.include_router(functions_route.router)
app.include_router(auntmia_route.router)
app.include_router(barelist_route.router)
app.include_router(boobpedia_route.router)
app.include_router(eporner_route.router)
app.include_router(erome_route.router)
app.include_router(freeones_route.router)
app.include_router(letsjerktv_route.router)
app.include_router(pimpandhost_route.router)
app.include_router(pornhub_route.router)
app.include_router(pornpics_route.router)
app.include_router(pornstar_route.router)
app.include_router(redgifs_route.router)
app.include_router(rule34_route.router)
app.include_router(redtube_route.router)
app.include_router(sexstories_route.router)
app.include_router(motherless_route.router)
app.include_router(tnaflix_route.router)
app.include_router(xhamster_route.router)
app.include_router(xnxx_route.router)
app.include_router(xvideos_route.router)
app.include_router(spankbang_route.router)
app.include_router(hqporner_route.router)
app.include_router(egooners_route.router)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ALLOWED_ORIGINS,
    allow_credentials="*" not in config.CORS_ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = Logger(config)


        
@app.get("/")
async def root(request: Request):
    # await rate_limit(request)
    return {
        "status": "ok",
        "version": config.VERSION,
        "service": config.APP_NAME,
        "timestamp": dt.datetime.utcnow().isoformat() + "Z",
        "docs": "/docs"
    }

@app.get('/robots.txt', response_class=PlainTextResponse, include_in_schema=False)
async def robots():
    data = """User-agent: *\nAllow: /"""
    return data

@app.get("/favicon.ico", response_class=FileResponse, include_in_schema=False)
async def favicon():
    return FileResponse(config.FAVICON)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=config.APP_NAME,
        version=config.VERSION,
        description="Self-hosted adult content scraping and aggregation API.",
        routes=app.routes,
    )
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
