import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
from urllib.parse import urlencode


class TnaflixApi:
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.tnaflix.com"
        self.headers = headers
        self.proxies = proxies

    def scrape_feed(self, page_number: int = 0, feed_type: str = "new", duration: str = "") -> List[Dict[str, str]]:
        valid_feed_types = ["new", "featured", "toprated"]
        if feed_type not in valid_feed_types:
            feed_type = "new"

        # Construct URL
        url = self.BASE_URL
        if feed_type:
            url += f"/{feed_type}"
        if page_number > 0:
            url += f"/{page_number}"
        if duration in ["short", "medium", "long", "full"]:
            url += f"?{urlencode({'d': duration})}"

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        videos = []

        parent_div = soup.find("div", class_="video-list")
        if not parent_div:
            return []

        for video_div in parent_div.find_all("div", class_="col-xs-6 col-md-4 col-xl-3 mb-3"):
            try:
                video = {}

                thumb_link = video_div.find("a", class_="video-thumb")
                if not thumb_link:
                    continue

                title_elem = video_div.find("a", class_="video-title")
                video['title'] = title_elem.text.strip() if title_elem else "N/A"

                quality_elem = thumb_link.find("div", class_="thumb-icon max-quality")
                video['quality'] = quality_elem.text.strip() if quality_elem else "N/A"

                duration_elem = thumb_link.find("div", class_="thumb-icon video-duration")
                video['duration'] = duration_elem.text.strip() if duration_elem else "N/A"

                img_elem = thumb_link.find("img")
                video['thumbnail'] = (img_elem.get("src") or img_elem.get("data-src", "N/A")).strip()

                video['thumbnail_trailer'] = thumb_link.get("data-trailer", "N/A").strip()

                video_url = thumb_link.get("href", "N/A").strip()
                video['url'] = self.BASE_URL + video_url if video_url != "N/A" and not video_url.startswith("http") else video_url

                # Extract profile link and username
                profile_link = video_div.find("a", class_=lambda c: c and "badge-video-info" in c)
                if profile_link:
                    user_profile_url = profile_link.get("href", "N/A").strip()
                    username = profile_link.text.strip()
                    video['user_profile_url'] = user_profile_url
                    video['username'] = username
                else:
                    video['user_profile_url'] = "N/A"
                    video['username'] = "N/A"

                # Extract views
                views_container = video_div.find("div", class_="me-2")
                views_elem = views_container.find("i", class_="icon-eye") if views_container else None
                video['views'] = views_elem.next_sibling.strip() if views_elem and views_elem.next_sibling else "N/A"

                # Extract likes
                likes_container = views_container.find_next_sibling("div") if views_container else None
                likes_elem = likes_container.find("i", class_="icon-thumb-up") if likes_container else None
                video['likes'] = likes_elem.next_sibling.strip() if likes_elem and likes_elem.next_sibling else "N/A"

                videos.append(video)

            except Exception as e:
                continue

        return videos

    def scrape_categories(self) -> List[Dict[str, str]]:
        url = f"{self.BASE_URL}/categories"
        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        categories = []

        for category_div in soup.find_all("div", class_="col-6 col-sm-4 col-xl-2 mb-3"):
            try:
                # Title
                title_elem = category_div.find("div", class_="thumb-title")
                title = title_elem.text.strip() if title_elem else "N/A"

                # Image
                img_elem = category_div.find("img")
                image = img_elem.get("src", "N/A").strip() if img_elem else "N/A"

                # Views and Video Count
                stats_div = category_div.find("div", class_="text-small p-1")
                views = "N/A"
                video_count = "N/A"
                if stats_div:
                    spans = stats_div.find_all("span")
                    for span in spans:
                        if "icon-video-camera" in str(span):
                            views = span.text.replace("icon-video-camera", "").strip()
                        elif "icon-rss" in str(span):
                            video_count = span.text.replace("icon-rss", "").strip()

                categories.append({
                    "title": title,
                    "image": image,
                    "views": views,
                    "video_count": video_count
                })
            except Exception as e:
                continue

        return categories

    def scrape_search(self, query: str, page_number: int = 1, uploaded_when: str = "", duration: str = "") -> List[Dict[str, str]]:
        # Validate inputs
        valid_uploaded_when = ["day", "week", "month", "year"]
        valid_durations = ["short", "medium", "long", "full"]
        if uploaded_when not in valid_uploaded_when:
            uploaded_when = ""
        if duration not in valid_durations:
            duration = ""

        # Construct URL
        params = {"what": query}
        if page_number > 1:
            params["page"] = page_number
        if uploaded_when:
            params["u"] = uploaded_when
        if duration:
            params["d"] = duration
        url = f"{self.BASE_URL}/search?{urlencode(params)}"

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        videos = []

        parent_div = soup.find("div", class_="video-list")
        if not parent_div:
            return []

        for video_div in parent_div.find_all("div", class_="col-xs-6 col-md-4 col-xl-3 mb-3"):
            try:
                video = {}

                thumb_link = video_div.find("a", class_="video-thumb")
                if not thumb_link:
                    continue

                title_elem = video_div.find("a", class_="video-title")
                video['title'] = title_elem.text.strip() if title_elem else "N/A"

                quality_elem = thumb_link.find("div", class_="thumb-icon max-quality")
                video['quality'] = quality_elem.text.strip() if quality_elem else "N/A"

                duration_elem = thumb_link.find("div", class_="thumb-icon video-duration")
                video['duration'] = duration_elem.text.strip() if duration_elem else "N/A"

                img_elem = thumb_link.find("img")
                video['thumbnail'] = (img_elem.get("src") or img_elem.get("data-src", "N/A")).strip()

                video['thumbnail_trailer'] = thumb_link.get("data-trailer", "N/A").strip()

                video_url = thumb_link.get("href", "N/A").strip()
                video['url'] = self.BASE_URL + video_url if video_url != "N/A" and not video_url.startswith("http") else video_url

                profile_link = video_div.find("a", class_=lambda c: c and "badge-video-info" in c)
                if profile_link:
                    user_profile_url = profile_link.get("href", "N/A").strip()
                    video['user_profile_url'] = self.BASE_URL + user_profile_url if user_profile_url != "N/A" and not user_profile_url.startswith("http") else user_profile_url
                    video['username'] = profile_link.text.strip()
                else:
                    video['user_profile_url'] = "N/A"
                    video['username'] = "N/A"

                views_container = video_div.find("div", class_="me-2")
                views_elem = views_container.find("i", class_="icon-eye") if views_container else None
                video['views'] = views_elem.next_sibling.strip() if views_elem and views_elem.next_sibling else "N/A"

                likes_container = views_container.find_next_sibling("div") if views_container else None
                likes_elem = likes_container.find("i", class_="icon-thumb-up") if likes_container else None
                video['likes'] = likes_elem.next_sibling.strip() if likes_elem and likes_elem.next_sibling else "N/A"

                videos.append(video)
            except Exception as e:
                continue

        return videos

    def scrape_video_info(self, video_url: str) -> Dict[str, Union[str, List[str], Dict[str, str]]]:
	    try:
	        response = requests.get(video_url, headers=self.headers, proxies=self.proxies, timeout=10)
	        response.raise_for_status()
	    except requests.RequestException as e:
	        return {}

	    soup = BeautifulSoup(response.text, "html.parser")
	    video_info = {}

	    # Title
	    title_elem = soup.find("h1")
	    video_info["title"] = title_elem.text.strip() if title_elem else "N/A"

	    # URL
	    video_info["url"] = video_url

	    # Thumbnail Placeholder
	    placeholder_elem = soup.find("img", id="video-player-placeholder")
	    video_info["thumbnail_placeholder"] = placeholder_elem.get("src", "N/A").strip() if placeholder_elem else "N/A"

	    # Video MP4 URLs with Quality
	    video_elem = soup.find("video", id="video-player")
	    video_urls = {}
	    if video_elem:
	        for source in video_elem.find_all("source"):
	            quality = source.get("size", "N/A")
	            url = source.get("src", "N/A").strip()
	            if quality != "N/A" and url != "N/A":
	                video_urls[quality] = url
	    video_info["video_urls"] = video_urls

	    # Likes
	    likes_elem = soup.find("div", id="thumbs-up")
	    video_info["likes"] = likes_elem.find("span", class_="thumb-count").text.strip() if likes_elem and likes_elem.find("span", class_="thumb-count") else "N/A"

	    # Dislikes
	    dislikes_elem = soup.find("div", id="thumbs-down")
	    video_info["dislikes"] = dislikes_elem.find("span", class_="thumb-count").text.strip() if dislikes_elem and dislikes_elem.find("span", class_="thumb-count") else "N/A"

	    # Video Badges
	    badges = []
	    badge_elems = soup.find_all("a", class_="badge badge-video")
	    for badge in badge_elems:
	        badge_text = badge.text.strip()
	        if badge_text:
	            badges.append(badge_text)
	    video_info["badges"] = badges

	    # Views
	    views_elem = soup.find("span", class_="badge badge-video btn-nohover my-auto", string=lambda s: "icon-eye" in str(s))
	    video_info["views"] = views_elem.text.replace("icon-eye", "").strip() if views_elem else "N/A"

	    # Video Date
	    date_elem = soup.find("span", class_="badge badge-video btn-nohover my-auto", string=lambda s: "icon-clock-o" in str(s))
	    video_info["video_date"] = date_elem.text.replace("icon-clock-o", "").strip() if date_elem else "N/A"

	    # Description
	    desc_elem = soup.find("p", class_="video-detail-description")
	    video_info["description"] = desc_elem.text.replace("Description:", "").strip() if desc_elem else "N/A"

	    # Tags
	    video_data = soup.find("div", id="video-data")
	    tags = []
	    if video_data and video_data.text:
	        try:
	            import json
	            tags_data = json.loads(video_data.text)
	            tags = tags_data.get("tags", "").split(",") if tags_data.get("tags") else []
	            tags = [tag.strip() for tag in tags if tag.strip()]
	        except json.JSONDecodeError:
	            tags = []
	    video_info["tags"] = tags

	    # Duration
	    video_meta = soup.find("div", id="video-meta")
	    duration = "N/A"
	    if video_meta and video_meta.get("data-duration"):
	        try:
	            duration_secs = int(video_meta.get("data-duration"))
	            minutes, seconds = divmod(duration_secs, 60)
	            duration = f"{minutes}:{seconds:02d}"
	        except ValueError:
	            duration = "N/A"
	    video_info["duration"] = duration

	    return video_info