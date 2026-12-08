# pornhub_scraper.py
import re
import json
import requests
from bs4 import BeautifulSoup
from typing import Union, Dict, List, Optional, Tuple
from urllib.parse import urlencode, urlparse, parse_qs
from pornhub_api import PornhubApi

from ..tools import parse_views


class PornhubApiClass:
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.api = PornhubApi()
        self.SITE_BASE_URL = "https://www.pornhub.com"
        self.SITE_HEADERS = headers or {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        self.proxies = proxies

        # Filter mappings based on HTML
        self.FILTERS = {
            "ordering": {
                "trending": "t",
                "most_viewed": "mv",
                "most_subscribed": "ms",
                "alphabetical": "a",
                "num_videos": "nv",
                "random": "r"
            },
            "performer_type": {
                "amateur": "amateur",
                "pornstar": "pornstar"
            },
            "gender": {
                "all": None,
                "male": "male",
                "female": "female",
                "trans_woman": "m2f",
                "trans_man": "f2m"
            },
            "piercings": {
                "all": None,
                "yes": "yes",
                "no": "no"
            },
            "ethnicity": {
                "all": None,
                "asian": "asian",
                "black": "black",
                "indian": "indian",
                "latin": "latin",
                "middle_eastern": "middle+eastern",
                "mixed": "mixed",
                "white": "white",
                "other": "other"
            },
            "hair_color": {
                "all": None,
                "auburn": "auburn",
                "bald": "bald",
                "black": "black",
                "blonde": "blonde",
                "brunette": "brunette",
                "grey": "grey",
                "red": "red",
                "various": "various",
                "other": "other"
            },
            "tattoos": {
                "all": None,
                "yes": "yes",
                "no": "no"
            },
            "breast_type": {
                "all": None,
                "natural": "natural",
                "fake": "fake"
            },
            "cup_size": {
                "all": None,
                "a": "a",
                "b": "b",
                "c": "c",
                "d": "d",
                "e": "e",
                "f_z": "f-z"
            }
        }

    def _build_url(self, **filters) -> str:
        base = f"{self.SITE_BASE_URL}/pornstars"
        params = {}

        o = filters.get("ordering")
        if o and o in self.FILTERS["ordering"]:
            params["o"] = self.FILTERS["ordering"][o]

        performer_type = filters.get("performer_type")
        if performer_type and performer_type in self.FILTERS["performer_type"]:
            params["performerType"] = self.FILTERS["performer_type"][performer_type]

        for key in ["gender", "piercings", "ethnicity", "hair_color", "tattoos", "breast_type", "cup_size"]:
            val = filters.get(key)
            if val and val != "all" and key in self.FILTERS and val in self.FILTERS[key]:
                mapped = self.FILTERS[key][val]
                if mapped:
                    params[key.replace("_", "") if key in ["hair_color", "breast_type", "cup_size"] else key] = mapped

        page = filters.get("page", 1)
        if page > 1:
            params["page"] = page

        query = urlencode(params, doseq=True)
        return f"{base}?{query}" if query else base

    def _extract_viewkey(self, url: str) -> Optional[str]:
        """Return the viewkey from a full Pornhub video URL or embed URL."""
        parsed = urlparse(url.strip())
        if "viewkey" in parse_qs(parsed.query):
            return parse_qs(parsed.query)["viewkey"][0]
        # embed page: /embed/<viewkey>
        path = parsed.path
        if path.startswith("/embed/"):
            return path.split("/", 2)[-1]
        return None

    def _parse_profile_page(self, soup: BeautifulSoup, url: str, profile_type: str) -> Dict:
        """
        Parse a single profile page (pornstar or model) into a flat dict.
        The dict is deliberately *partial* – missing keys are omitted.
        """
        data: Dict[str, Any] = {
            "url": url,
            "type": profile_type,
        }

        # ── Basic info ─────────────────────────────────────────────────────
        h1 = soup.find("h1", itemprop="name")
        if h1:
            data["name"] = h1.get_text(strip=True)

        # ── Images ───────────────────────────────────────────────────────
        avatar = soup.find("img", id="getAvatar")
        if avatar and avatar.get("src"):
            data["avatar"] = avatar["src"]

        cover = soup.find("img", id="coverPictureDefault")
        if cover and cover.get("src"):
            data["cover"] = cover["src"]

        # ── Badges ───────────────────────────────────────────────────────
        data["verified"] = bool(soup.find("i", class_="verifiedIcon"))
        data["award_winner"] = bool(soup.find("span", class_=re.compile("trophy")))

        # ── Ranks ────────────────────────────────────────────────────────
        ranks: Dict[str, str] = {}
        ranking_info = soup.find("div", class_="rankingInfo")
        if ranking_info:
            # main rank
            main = ranking_info.find("div", class_="infoBox")
            if main:
                big = main.find("span", class_="big")
                title = main.find("div", class_="title")
                if big and title:
                    key = title.get_text(strip=True).lower().replace(" ", "_")
                    ranks[key] = big.get_text(strip=True)

            # detail ranks
            for detail in ranking_info.find_all("div", class_="infoBox rankDetails"):
                big = detail.find("span", class_="big")
                title = detail.find("div", class_="title")
                if big and title:
                    key = title.get_text(strip=True).lower().replace(" ", "_")
                    ranks[key] = big.get_text(strip=True)

        if ranks:
            data["ranks"] = ranks

        # ── Stats (views, subs, profile views) ───────────────────────────
        stats: Dict[str, int] = {}
        for box in soup.find_all("div", class_="infoBox"):
            title = box.find("div", class_="title")
            big   = box.find("span", class_="big")
            if not (title and big):
                continue
            key   = title.get_text(strip=True).lower().replace(" ", "_")
            value = big.get_text(strip=True)

            if "video views" in key:
                stats["video_views"] = parse_views(value)
            elif "subscribers" in key:
                stats["subscribers"] = parse_views(value)
            elif "profile views" in key:
                stats["profile_views"] = parse_views(value)

        if stats:
            data["stats"] = stats

        # ── Short “About” blurb ───────────────────────────────────────────
        about_sec = soup.find("section", class_="aboutMeSection")
        if about_sec:
            blurb = about_sec.find_next("div")
            if blurb:
                data["about"] = blurb.get_text(strip=True)

        # ── Full biography (pornstar pages only) ────────────────────────
        bio_block = soup.find("div", class_=re.compile("biographyText"))
        if bio_block:
            # The last <div> inside the block usually holds the text
            bio_div = bio_block.find_all("div")[-1] if bio_block.find_all("div") else None
            if bio_div:
                data["bio"] = bio_div.get_text(strip=True)

        # ── Detailed info (measurements, gender, …) ───────────────────────
        details: Dict[str, str] = {}
        for piece in soup.find_all("div", class_="infoPiece"):
            spans = piece.find_all("span")
            if len(spans) < 2:
                continue
            key   = spans[0].get_text(strip=True).rstrip(":").lower().replace(" ", "_")
            value = spans[1].get_text(strip=True)
            details[key] = value
        if details:
            data["details"] = details

        # ── Social links ──────────────────────────────────────────────────
        social_links: List[Dict[str, str]] = []
        social_ul = soup.find("ul", class_="socialList")
        if social_ul:
            for li in social_ul.find_all("li"):
                a = li.find("a", href=True)
                if not a:
                    continue
                platform = "unknown"
                href = a["href"]

                if "official" in href or li.find("i", class_="officialSiteIcon"):
                    platform = "official"
                elif li.find("i", class_="ph-icon-twitterX"):
                    platform = "twitter"
                elif "instagram" in href:
                    platform = "instagram"
                elif "onlyfans" in href:
                    platform = "onlyfans"
                elif "amazon" in href:
                    platform = "amazon"

                social_links.append({"platform": platform, "url": href})
        if social_links:
            data["social_links"] = social_links

        return data

    def _scrape_player_json(self, viewkey: str) -> Dict:
        """
        Load the embed page[](https://www.pornhub.com/embed/<viewkey>) and
        pull the big `flashvars_<id>` JSON that contains every media route,
        thumbnails, VR flag, defaultQuality list, etc.
        """
        embed_url = f"{self.SITE_BASE_URL}/view_video.php?viewkey={viewkey}"
        try:
            resp = requests.get(
                embed_url,
                headers=self.SITE_HEADERS,
                proxies=self.proxies,
                timeout=15,
            )
            resp.raise_for_status()
        except Exception as exc:
            return {"error": f"Failed to fetch embed page: {exc}"}

        soup = BeautifulSoup(resp.text, "html.parser")
        script_tags = soup.find_all("script", string=re.compile(r"var\s+flashvars_\d+"))
        if not script_tags:
            return {"error": "flashvars not found in embed page"}

        # The JSON lives inside the first (and only) flashvars_… assignment
        script = script_tags[0].string
        # Find the object literal after the = sign
        json_str = re.search(r"var\s+flashvars_\d+\s*=\s*({.+});", script)
        if not json_str:
            return {"error": "Could not parse flashvars JSON"}

        try:
            data = json.loads(json_str.group(1))
        except json.JSONDecodeError as exc:
            return {"error": f"JSON decode error: {exc}"}

        # Normalise a few fields that are useful for the public endpoint
        cleaned = {
            "isVR": bool(data.get("isVR", 0)),
            "video_duration": int(data.get("video_duration", 0)),
            "defaultQuality": data.get("defaultQuality", []),
            "mediaDefinitions": data.get("mediaDefinitions", []),
            "thumbs": data.get("thumbs", {}),
            "image_url": data.get("image_url"),      # single thumbnail
            "video_title": data.get("video_title"),
            "link_url": data.get("link_url"),
        }
        return cleaned

    def get_pornstars(
        self,
        ordering: Optional[str] = "trending",
        performer_type: Optional[str] = None,
        gender: Optional[str] = "all",
        piercings: Optional[str] = "all",
        ethnicity: Optional[str] = "all",
        hair_color: Optional[str] = "all",
        tattoos: Optional[str] = "all",
        breast_type: Optional[str] = "all",
        cup_size: Optional[str] = "all",
        page: Optional[int] = 1
    ) -> Dict:
        """
        Scrape pornstars with full filter support from HTML.
        """
        url = self._build_url(
            ordering=ordering,
            performer_type=performer_type,
            gender=gender,
            piercings=piercings,
            ethnicity=ethnicity,
            hair_color=hair_color,
            tattoos=tattoos,
            breast_type=breast_type,
            cup_size=cup_size,
            page=page
        )

        try:
            response = requests.get(url, headers=self.SITE_HEADERS, proxies=self.proxies, timeout=10)
            if response.status_code != 200:
                return {"error": "Failed to fetch page", "status_code": response.status_code}

            soup = BeautifulSoup(response.text, "html.parser")
            container = soup.find("ul", id="popularPornstars")
            if not container:
                return {"pornstars": [], "page": page, "has_next": False}

            pornstars = []
            for li in container.find_all("li", class_="performerCard"):
                if li.get("class") and "sniperModeEngaged" in li.get("class"):
                    continue  # skip ads

                wrap = li.find("div", class_="wrap")
                if not wrap:
                    continue

                # Image & URL
                a_tag = wrap.find("a", href=True)
                img_tag = a_tag.find("img") if a_tag else None
                profile_url = f"{self.SITE_BASE_URL}{a_tag['href']}" if a_tag else ""
                thumb = img_tag["data-thumb_url"] if img_tag and "data-thumb_url" in img_tag.attrs else ""

                # Name
                name_span = wrap.find("span", class_="performerCardName")
                full_name = name_span.get_text(strip=True) if name_span else ""
                # Remove badges from name
                for badge in name_span.find_all(class_=re.compile("performerIcon|modelBadges")) if name_span else []:
                    badge.decompose()
                clean_name = name_span.get_text(strip=True) if name_span else full_name

                # Rank
                rank_span = wrap.find("span", class_="rank_number")
                rank = rank_span.get_text(strip=True) if rank_span else None

                # Videos & Views
                videos_span = wrap.find("span", class_="videosNumber")
                views_span = wrap.find("span", class_="viewsNumber")
                videos = parse_views(videos_span.get_text(strip=True).split(' ')[0]) if videos_span else "0 Videos"
                views = parse_views(views_span.get_text(strip=True).split(' ')[0]) if views_span else "0 Views"

                # Badges
                verified = bool(wrap.find("i", class_="verifiedIcon"))
                award = bool(wrap.find("i", class_=re.compile("trophy")))

                # Type (pornstar or model)
                is_model = "modelLi" in li.get("class", [])

                pornstar = {
                    "name": clean_name,
                    "url": profile_url,
                    "thumbnail": thumb,
                    "rank": rank,
                    "videos": videos,
                    "views": views,
                    "verified": verified,
                    "award_winner": award,
                    "is_model": is_model
                }
                pornstars.append(pornstar)

            # Pagination
            pagination = soup.find("div", class_="pagination")
            has_next = bool(pagination and pagination.find("li", class_="page_next"))

            return {
                "pornstars": pornstars,
                "page": page,
                "has_next": has_next,
                "total": len(pornstars),
                "url": url
            }

        except Exception as e:
            logger.error(f"Scraping error: {e}")
            return {"error": str(e), "status_code": 500}

    # Keep existing API methods
    def get_video_by_id(self, video_id: str) -> Dict:
        try:
            video = self.api.video.get_by_id(video_id)
            if not video:
                return {"video": None}

            return {
                "video": {
                    "title": video.title,
                    "duration": video.duration,
                    "views": video.views,
                    "video_id": video.video_id,
                    "rating": video.rating,
                    "ratings": video.ratings,
                    "url": str(video.url),
                    "default_thumb": str(video.default_thumb),
                    "thumb": str(video.thumb),
                    "publish_date": video.publish_date.isoformat() if video.publish_date else None,
                    "segment": video.segment,
                    "thumbs": [
                        {"size": t.size, "width": t.width, "height": t.height, "src": str(t.src)}
                        for t in video.thumbs
                    ],
                    "tags": [t.tag_name for t in video.tags],
                    "categories": [c.category for c in video.categories],
                    "pornstars": [p.pornstar_name for p in video.pornstars]
                }
            }
        except Exception as e:
            return {"error": str(e)}

    def search(self, q: str, **kwargs):
        try:
            results = self.api.search.search_videos(q=q, **kwargs)
            videos = []
            for vid in results:
                videos.append({
                    "title": vid.title,
                    "duration": vid.duration,
                    "views": vid.views,
                    "video_id": vid.video_id,
                    "rating": vid.rating,
                    "url": str(vid.url),
                    "thumb": str(vid.thumb),
                    "publish_date": vid.publish_date.isoformat() if vid.publish_date else None,
                    "pornstars": [p.pornstar_name for p in vid.pornstars]
                })
            return {"videos": videos}
        except Exception as e:
            return {"error": str(e)}

    def get_profile(self, name: str) -> Dict:
        """
        Fetch a performer profile.

        * Tries **/pornstar/<name>** first.
        * If that 404s, tries **/model/<name>**.
        * **If both pages exist** – merges the data:
            – pornstar page wins on *bio*, *ranks*, *stats*, *details*.
            – model page adds any extra fields that were missing.
        * Returns a **single consolidated dict** (or an error dict).
        """
        name = name.strip().lower().replace(" ", "-")
        base = self.SITE_BASE_URL

        def fetch(url: str) -> Tuple[Optional[BeautifulSoup], str]:
            try:
                r = requests.get(
                    url,
                    headers=self.SITE_HEADERS,
                    proxies=self.proxies,
                    timeout=15,
                    allow_redirects=True,
                )
                if r.status_code != 200:
                    return None, r.url
                return BeautifulSoup(r.text, "html.parser"), r.url
            except Exception:
                return None, url

        # 1. Pornstar page
        pornstar_url = f"{base}/pornstar/{name}"
        pornstar_soup, pornstar_final = fetch(pornstar_url)

        # 2. Model page (only if pornstar failed *or* we want to merge)
        model_url = f"{base}/model/{name}"
        model_soup, model_final = fetch(model_url)

        # ── No page found ───────────────────────────────────────────────
        if not pornstar_soup and not model_soup:
            return {"error": "Profile not found", "name": name}

        # ── Merge logic ──────────────────────────────────────────────────
        def deep_merge(target: Dict, source: Dict) -> None:
            """In-place deep merge – dicts, lists, primitives."""
            for k, v in source.items():
                if k not in target:
                    target[k] = v
                    continue

                # dict → recurse
                if isinstance(v, dict) and isinstance(target.get(k), dict):
                    deep_merge(target[k], v)
                    continue

                # list → extend (dedupe by URL for social links)
                if isinstance(v, list) and isinstance(target.get(k), list):
                    if k == "social_links":
                        seen = {x["url"] for x in target[k]}
                        target[k].extend([x for x in v if x["url"] not in seen])
                    else:
                        target[k].extend(v)
                    continue

                # primitive → keep source only if target is None/empty
                if target[k] in (None, "", {}):
                    target[k] = v

        # Start with the richer page (pornstar if it exists)
        primary = self._parse_profile_page(pornstar_soup, pornstar_final, "pornstar") if pornstar_soup else {}
        secondary = self._parse_profile_page(model_soup, model_final, "model") if model_soup else {}

        # If we only have a model page, return it directly
        if not primary:
            return secondary

        # Merge secondary (model) into primary (pornstar)
        deep_merge(primary, secondary)

        # Ensure top-level fields are present
        primary.setdefault("name", secondary.get("name"))
        primary.setdefault("avatar", secondary.get("avatar"))
        primary.setdefault("cover", secondary.get("cover"))

        return primary