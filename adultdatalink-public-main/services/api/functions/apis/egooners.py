import html
import re
from typing import Dict, List, Union
import requests
from bs4 import BeautifulSoup


class EgoonersApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://egooners.com"
        self.headers = headers or {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        self.proxies = proxies

    def _parse_posts(self, posts: List[Dict]) -> List[Dict[str, str]]:
        videos: List[Dict[str, str]] = []
        for p in posts:
            raw_title = (p.get("title") or {}).get("rendered") or "Untitled"
            title = html.unescape(raw_title).strip()
            video_url = p.get("link") or ""
            thumb = ""
            fm = (p.get("_embedded") or {}).get("wp:featuredmedia") or []
            if fm and isinstance(fm, list) and isinstance(fm[0], dict):
                thumb = fm[0].get("source_url") or ""

            if not video_url:
                continue

            videos.append({
                "id": str(p.get("id") or video_url),
                "title": title,
                "video_url": video_url,
                "thumbnail": thumb,
                "date": p.get("date") or "",
            })
        return videos

    def scrape_feed(self, page: int = 1, per_page: int = 24) -> List[Dict[str, str]]:
        page = max(1, int(page or 1))
        per_page = max(1, min(40, int(per_page or 24)))
        resp = requests.get(
            f"{self.BASE_URL}/wp-json/wp/v2/posts",
            params={"per_page": per_page, "page": page, "_embed": 1},
            headers=self.headers,
            proxies=self.proxies,
            timeout=10,
        )
        if resp.status_code == 400:
            return []
        resp.raise_for_status()
        data = resp.json()
        return self._parse_posts(data if isinstance(data, list) else [])

    def scrape_search(self, query: str, page: int = 1, per_page: int = 24) -> List[Dict[str, str]]:
        page = max(1, int(page or 1))
        per_page = max(1, min(40, int(per_page or 24)))
        resp = requests.get(
            f"{self.BASE_URL}/wp-json/wp/v2/posts",
            params={"search": query.strip(), "per_page": per_page, "page": page, "_embed": 1},
            headers=self.headers,
            proxies=self.proxies,
            timeout=10,
        )
        if resp.status_code == 400:
            return []
        resp.raise_for_status()
        data = resp.json()
        return self._parse_posts(data if isinstance(data, list) else [])

    def scrape_video_info(self, video_url: str) -> Dict[str, str]:
        resp = requests.get(video_url, headers=self.headers, proxies=self.proxies, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        embed_url = ""
        for iframe in soup.find_all("iframe", src=True):
            src = iframe["src"].strip()
            if src and "googletagmanager" not in src and "ads" not in src.lower():
                embed_url = f"https:{src}" if src.startswith("//") else src
                break

        mp4_url = ""
        m = re.search(r'(https?://[^\s"\'<>]+\.mp4(?:\?[^\s"\'<>]*)?)', resp.text, re.I)
        if m:
            mp4_url = m.group(1)

        title_el = soup.find("h1")
        return {
            "title": title_el.get_text(strip=True) if title_el else "",
            "video_url": video_url,
            "embed_url": embed_url,
            "video_mp4_url": mp4_url,
        }
