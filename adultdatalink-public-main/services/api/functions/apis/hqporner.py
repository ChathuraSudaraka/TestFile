import re
from typing import Dict, List, Union
from urllib.parse import urlencode
import requests
from bs4 import BeautifulSoup


class HqpornerApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://hqporner.com"
        self.headers = headers or {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        self.proxies = proxies

    def _fix_url(self, url: str) -> str:
        if not url:
            return ""
        url = url.strip()
        if url.startswith("//"):
            return f"https:{url}"
        if url.startswith("/"):
            return f"{self.BASE_URL}{url}"
        return url

    def _parse_cards(self, html: str) -> List[Dict[str, str]]:
        soup = BeautifulSoup(html, "html.parser")
        videos: List[Dict[str, str]] = []
        seen = set()

        for section in soup.select("section.box.feature"):
            link = section.find("a", href=re.compile(r"^/hdporn/"))
            if not link:
                continue

            video_url = self._fix_url(link.get("href", ""))
            if not video_url or video_url in seen:
                continue
            seen.add(video_url)

            img = section.find("img")
            thumb = ""
            if img:
                thumb = self._fix_url(img.get("src") or img.get("data-src") or "")
            if not thumb:
                div = section.find("div", attrs={"onmouseleave": True})
                if div:
                    m = re.search(r'"(//[^"]+|https?://[^"]+)"', div.get("onmouseleave", ""))
                    if m:
                        thumb = self._fix_url(m.group(1))

            title_el = section.select_one("h3 a") or link
            title = (title_el.get_text(strip=True) if title_el else "") or (
                img.get("alt", "").strip() if img else ""
            ) or "Untitled"

            dur_el = section.select_one("span.icon.fa-clock-o")
            duration = dur_el.get_text(strip=True) if dur_el else ""

            videos.append({
                "title": title,
                "video_url": video_url,
                "thumbnail": thumb,
                "duration": duration,
            })

        return videos

    def scrape_feed(self, page: int = 1) -> List[Dict[str, str]]:
        page = max(1, int(page or 1))
        url = f"{self.BASE_URL}/" if page == 1 else f"{self.BASE_URL}/hdporn/{page}"
        resp = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
        resp.raise_for_status()
        return self._parse_cards(resp.text)

    def scrape_search(self, query: str, page: int = 1) -> List[Dict[str, str]]:
        page = max(1, int(page or 1))
        params = {"q": query.strip()}
        if page > 1:
            params["p"] = str(page)
        url = f"{self.BASE_URL}/?{urlencode(params)}"
        resp = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
        resp.raise_for_status()
        return self._parse_cards(resp.text)

    def scrape_video_info(self, video_url: str) -> Dict[str, str]:
        resp = requests.get(video_url, headers=self.headers, proxies=self.proxies, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        iframe = soup.find("iframe", src=True)
        embed_url = self._fix_url(iframe["src"]) if iframe else ""
        title_el = soup.find("h1")
        return {
            "title": title_el.get_text(strip=True) if title_el else "",
            "video_url": video_url,
            "embed_url": embed_url,
        }
