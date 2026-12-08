# adultdatalink

Source code for the adultdatalink scraper API and analytics engine. The hosted service has shut down, and this is the code it ran on, released under the MIT license.

> **Archived and unmaintained.** No support, issues or pull requests will be handled. Scrapers break whenever the target sites change, so expect some of them to be out of date. Fork it and make it yours.

> **18+ only.** This project deals with adult content. Don't use it where that's illegal or for anyone under 18.

## What's in here

| Service | Path | Default port | What it does |
|---|---|---|---|
| **api** | `services/api` | 8000 | A stateless FastAPI service that scrapes and normalizes about 20 adult sites and wikis into JSON: search, video details, feeds, categories, performer info. There's no database. |
| **engine** | `services/engine` | 8005 | A FastAPI analytics service on top of the api. It provides keyword trends, stock-style OHLC performer metrics and indexes, scraping projects with zip export, video tools (split-screen, processing, stream proxies), YOLO object annotation, and simple recommendations. It stores data in SQLite. |

The engine calls the api over HTTP. You can run the api on its own.

**api route groups:** `/auntmia` `/barelist` `/boobpedia` `/eporner` `/erome` `/freeones` `/letsjerktv` `/motherless` `/pimpandhost` `/pornhub` `/pornpics` `/pornstar` `/redgifs` `/redtube` `/rule34` `/sexstories` `/tnaflix` `/xhamster` `/xnxx` `/xvideos` `/functions`

**engine route groups:** `/keywords` `/pornstar-calculation` `/companies` `/scraper` `/tasks` `/functions` `/annotation` `/machine-learning` `/reddit`

Each service serves interactive docs at `/docs`.

## Running it

You need Python 3.11. The engine also needs `ffmpeg` on your PATH.

```bash
# api
cd services/api
python3.11 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # optional, every value is optional
uvicorn main:app --host 127.0.0.1 --port 8000
```

```bash
# engine (in a second terminal)
cd services/engine
python3.11 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # set API_BASE_URL if the api isn't on 127.0.0.1:8000
uvicorn main:app --host 127.0.0.1 --port 8005
```

Run each service from its own directory, because static paths are relative to it. The engine creates its SQLite database on first start.

For the engine's `/annotation` routes, download the YOLOv3-tiny weights (about 35 MB, checksum-verified):

```bash
./scripts/get_weights.sh
```

## Configuration

Everything is set through environment variables or a `.env` file in the service directory. See each service's `.env.example`.

| Variable | Service | Purpose |
|---|---|---|
| `API_KEYS` | both | Comma-separated keys that are accepted as `Authorization: Bearer <key>`, `X-API-Key` or `?api_key=`. **If it's empty, there's no auth.** |
| `ADMIN_TOKEN` | both | Enables the `/admin` log endpoints. If it's empty, they're disabled. |
| `CORS_ORIGINS` | both | Comma-separated allowed origins. Defaults to `*`. |
| `PROXIES_FILE` | both | Optional proxy list in [proxyscrape](https://proxyscrape.com) JSON format. Without one, requests go out directly. |
| `RULE34_API_KEY`, `RULE34_USER_ID` | api | Needed for the `/rule34` routes. |
| `API_BASE_URL` | engine | Where the api lives. Defaults to `http://127.0.0.1:8000`. |
| `API_KEY` | engine | The key the engine sends to the api when the api has `API_KEYS` set. |
| `DATABASE_PATH` | engine | SQLite file location. |
| `NEWSAPI_KEY` | engine | Needed for `/companies/search-news` ([newsapi.org](https://newsapi.org)). |
| `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USERNAME`, `REDDIT_PASSWORD`, `REDDIT_USER_AGENT` | engine | Reddit script-app credentials for the `/reddit` routes. |

When `API_KEYS` is set on the engine, each key gets its own scraping projects and tasks. When it's empty, everything belongs to one `local` owner.

## Read before exposing it to the internet

- With `API_KEYS` empty, anyone who can reach the port can use it. Set keys or keep it on localhost.
- The engine's `/functions` routes include URL, HTML and JSON redirect and video/HLS stream proxies. These are effectively open proxies (SSRF risk). Put them behind auth and a network boundary, or remove them.
- Scraping can break the terms of service of the target sites. It's on you to check that your use is allowed where you are and by each site.
- None of the scraped content is hosted or included here. The code only fetches what the sites themselves publish.

## Status

This code was taken out of a larger private system and decoupled to run standalone. Accounts, billing, logging, storage and the CDN were removed. Smoke tests confirmed that both services boot, the api's live scrapers respond, and the engine-to-api calls work. The video, Reddit and annotation routes, and many individual scrapers, haven't been re-tested since extraction.

## License

[MIT](LICENSE)
