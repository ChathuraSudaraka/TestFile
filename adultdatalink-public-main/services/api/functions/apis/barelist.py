import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
from urllib.parse import urlencode
import re


class BarelistApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.barelist.com"
        self.headers = headers
        self.proxies = proxies

    def _make_absolute_url(self, url: str) -> str:
        """Convert relative URL to absolute."""
        if not url or url.startswith("http"):
            return url
        return self.BASE_URL + url

    def scrape_feed(self) -> List[Dict[str, str]]:
        """Scrape all requested sections from Barelist homepage."""
        try:
            response = requests.get(self.BASE_URL, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
        except requests.RequestException as e:
            return []

        items = []

        # Today's New Galleries
        gallery_section = soup.find("td", class_="combinedTxt")
        if gallery_section:
            for gallery in gallery_section.find_all("a", href=True, onmouseover=True):
                try:
                    model_tag = gallery.find_previous("a", href=re.compile(r"/models/id_\d+_.+\.html"))
                    model = model_tag.get_text(strip=True) if model_tag else "N/A"
                    model_url = self._make_absolute_url(model_tag["href"] if model_tag else "")

                    title = gallery.get_text(strip=True)
                    gallery_url = self._make_absolute_url(gallery["href"])

                    poster_match = re.search(r"showThumbnailVid\('([^']+)'\s*,", gallery.get("onmouseover", ""))
                    poster = poster_match.group(1) if poster_match else "N/A"

                    items.append({
                        "type": "new_gallery",
                        "title": title,
                        "model": model,
                        "model_url": model_url,
                        "gallery_url": gallery_url,
                        "likes": "N/A",  # Likes not available in this section
                        "poster": poster
                    })
                except Exception as e:
                    continue

        # Today's Most Popular Models
        popular_section = soup.find("td", class_="combinedTxt", string=re.compile(r"\d+\.\s+"))
        if popular_section:
            for model_link in popular_section.find_all("a", href=re.compile(r"/models/id_\d+_.+\.html")):
                try:
                    model_name = model_link.get_text(strip=True)
                    model_url = self._make_absolute_url(model_link["href"])

                    likes_match = re.search(r"\((\d+)\)", model_link.find_next(string=True))
                    likes = likes_match.group(1) if likes_match else "N/A"

                    items.append({
                        "type": "popular_model",
                        "model": model_name,
                        "model_url": model_url,
                        "likes": likes
                    })
                except Exception as e:
                    continue

        # Real Time Stream
        stream_section = soup.find_all("div", class_="mainBlockBorder")
        for item in stream_section:
            try:
                title_link = item.find("a", class_="MainBlockItem2")
                title = title_link.get_text(strip=True) if title_link else "N/A"
                gallery_url = self._make_absolute_url(title_link["href"] if title_link else "")

                model_link = item.find("a", href=re.compile(r"/models/id_\d+_.+\.html"))
                model = model_link.get_text(strip=True) if model_link else "N/A"
                model_url = self._make_absolute_url(model_link["href"] if model_link else "")

                poster_img = item.find("img")
                poster = self._make_absolute_url(poster_img["src"] if poster_img else "")

                likes_text = item.find(string=re.compile(r"Gallery Likes: \d+"))
                likes = re.search(r"Gallery Likes: (\d+)", likes_text).group(1) if likes_text else "0"

                items.append({
                    "type": "real_time_stream",
                    "title": title,
                    "model": model,
                    "model_url": model_url,
                    "gallery_url": gallery_url,
                    "likes": likes,
                    "poster": poster
                })
            except Exception as e:
                continue

        # Barelist Interviews, Articles, and Blogs
        table = soup.find("table", id="DataGrid1")
        if table:
            for row in table.find_all("tr"):
                try:
                    cols = row.find_all("td")
                    if len(cols) < 3:
                        continue

                    section_link = cols[0].find("a")
                    section = section_link.get_text(strip=True) if section_link else "N/A"

                    title_table = cols[1].find("table")
                    title_link = title_table.find("a", href=True, title=True)
                    feature_title = title_link["title"] if title_link else "N/A"
                    feature_url = self._make_absolute_url(title_link["href"] if title_link else "")

                    thumbnail = self._make_absolute_url(title_table.find("img")["src"] if title_table.find("img") else "")

                    posted = cols[2].get_text(strip=True) if cols[2] else "N/A"

                    items.append({
                        "type": "interviews_articles_blogs",
                        "section": section,
                        "feature_title": feature_title,
                        "feature_url": feature_url,
                        "posted": posted,
                        "thumbnail": thumbnail
                    })
                except Exception as e:
                    continue

        return items

    def get_video_information(self, video_id: Union[str, None] = None) -> dict:
        """
        Extract video and model information from a Barelist video page.

        Args:
            video_id (str, optional): Video ID (e.g., '37739') or full URL of the video page
                (e.g., 'https://www.barelist.com/video_37739_tgp/...').

        Returns:
            dict: A dictionary containing video and model metadata, or error details if the request fails.
                Structure includes:
                - name (str): Model's name.
                - profile_picture (str): URL to the model's profile image.
                - rank (str): Barelist rank of the model.
                - career (str): Model's career status.
                - country (str): Model's country of origin.
                - height (str): Model's height.
                - hair_color (str): Model's hair color.
                - bust_size (str): Model's bust size.
                - video_title (str): Video title.
                - raw_video_mp4_url (str): URL to the raw MP4 video file.
                - video_id (str): The video ID.
                - url (str): Canonical video URL.
                - error details (if applicable):
                    - message (str): Error message.
                    - code (int): HTTP status code or 400/500.
        """
        if not video_id:
            return {'message': 'No video ID or URL provided', 'code': 400}

        # Construct video URL
        if 'http' in video_id or 'www' in video_id:
            video_url = video_id
            video_id_match = re.search(r'video_(\d+)_tgp', video_url)
            video_id = video_id_match.group(1) if video_id_match else video_id
        else:
            video_url = f"{self.BASE_URL}/video_{video_id}_tgp/"

        # Fetch the video page
        try:
            response = requests.get(video_url, headers=self.headers, proxies=self.proxies, timeout=10)
            if response.status_code != 200:
                return {'message': f'Failed to fetch video page: HTTP {response.status_code}', 'code': response.status_code}
        except requests.RequestException as e:
            return {'message': f'Failed to fetch video page: {str(e)}', 'code': 500}

        # Parse the HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        video_info = {}

        # Extract Model Information
        model_block = soup.find("div", class_="hCellMI2")
        if model_block:
            # Name
            name_tag = model_block.find("a", href=re.compile(r"/models/id_\d+_.+\.html"))
            video_info["name"] = name_tag.get_text(strip=True) if name_tag else "N/A"

            # Profile Picture
            profile_img = soup.find("img", src=re.compile(r"models/.+\.jpg"))
            video_info["profile_picture"] = self._make_absolute_url(profile_img["src"]) if profile_img else "N/A"

            # Extract other model details
            details = model_block.get_text(strip=True).split("Barelist Rank:")
            if len(details) > 1:
                rank_part = details[1].split("Career:")
                video_info["rank"] = rank_part[0].strip() if rank_part else "N/A"
                
                career_part = rank_part[1].split("Country:") if len(rank_part) > 1 else []
                video_info["career"] = career_part[0].strip() if career_part else "N/A"
                
                country_part = career_part[1].split("Height:") if len(career_part) > 1 else []
                video_info["country"] = country_part[0].strip() if country_part else "N/A"
                
                height_part = country_part[1].split("Hair Color:") if len(country_part) > 1 else []
                video_info["height"] = height_part[0].strip() if height_part else "N/A"
                
                hair_part = height_part[1].split("Bust Size:") if len(height_part) > 1 else []
                video_info["hair_color"] = hair_part[0].strip() if hair_part else "N/A"
                
                video_info["bust_size"] = hair_part[1].strip() if len(hair_part) > 1 else "N/A"
            else:
                video_info["rank"] = "N/A"
                video_info["career"] = "N/A"
                video_info["country"] = "N/A"
                video_info["height"] = "N/A"
                video_info["hair_color"] = "N/A"
                video_info["bust_size"] = "N/A"
        else:
            video_info["name"] = "N/A"
            video_info["profile_picture"] = "N/A"
            video_info["rank"] = "N/A"
            video_info["career"] = "N/A"
            video_info["country"] = "N/A"
            video_info["height"] = "N/A"
            video_info["hair_color"] = "N/A"
            video_info["bust_size"] = "N/A"

        # Extract Video Title
        title_tag = soup.find("div", class_="tCell1")
        video_info["video_title"] = title_tag.get_text(strip=True) if title_tag else soup.title.get_text(strip=True)

        # Extract Raw Video MP4 URL
        video_tag = soup.find("video", id="my-video")
        video_info["raw_video_mp4_url"] = self._make_absolute_url(video_tag["src"]) if video_tag and video_tag.get("src") else "N/A"

        # Additional Metadata
        video_info["video_id"] = video_id
        video_info["url"] = video_url

        return video_info

    def search_barelist(self, query: str, search_type: str = "all") -> List[Dict[str, str]]:
        """
        Search Barelist for models, scenes, pictures, or videos based on the query.

        Args:
            query (str): The search term (e.g., 'Abella Danger').
            search_type (str): Type of search ('all', 'models', 'galleries', 'pictures', 'videos'). Default is 'all'.

        Returns:
            List[Dict[str, str]]: A list of dictionaries containing search results, or an empty list if the request fails.
                Each dictionary may include:
                - For models:
                    - type (str): 'model'
                    - name (str): Model's name
                    - alias (str): Model's alias or 'None'
                    - total_galleries (str): Number of galleries
                    - rank (str): Barelist rank
                    - match_percentage (str): Match percentage
                    - model_url (str): URL to model page
                    - thumbnail (str): URL to model thumbnail
                - For scenes (pictures/videos):
                    - type (str): 'picture' or 'video'
                    - title (str): Scene title
                    - scene_url (str): URL to scene page
                    - thumbnail (str): URL to scene thumbnail
                    - model (str): Associated model's name
                    - model_url (str): URL to associated model's page
        """
        if not query:
            return []

        # Construct search URL based on search_type
        search_params = {'s': query}
        if search_type == "models":
            search_url = f"{self.BASE_URL}/search/search.aspx"
        elif search_type == "galleries":
            search_url = f"{self.BASE_URL}/search/search.aspx?{urlencode({'s': query, 'g': '1'})}"
        elif search_type == "pictures":
            search_url = f"{self.BASE_URL}/search/search.aspx?{urlencode({'s': query, 'g': '2'})}"
        elif search_type == "videos":
            search_url = f"{self.BASE_URL}/search/search.aspx?{urlencode({'s': query, 'g': '3'})}"
        else:
            search_url = f"{self.BASE_URL}/search/searchMain.aspx?{urlencode({'s': query})}"

        # Fetch the search page
        try:
            response = requests.get(search_url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
        except requests.RequestException as e:
            return []

        items = []

        # Extract Models
        if search_type in ["all", "models"]:
            model_section = soup.find("div", id="ResultSet")
            if model_section:
                for model_row in model_section.find_all("tr"):
                    try:
                        model_info = {}
                        model_info["type"] = "model"
                        
                        # Model Name and URL
                        model_link = model_row.find("a", href=re.compile(r"/models/id_\d+_.+\.html"))
                        model_info["name"] = model_link.get_text(strip=True).split(" -")[0] if model_link else "N/A"
                        model_info["model_url"] = self._make_absolute_url(model_link["href"]) if model_link else "N/A"
                        
                        # Total Galleries
                        total_galleries = re.search(r"Total Galleries: (\d+)", model_row.get_text(strip=True))
                        model_info["total_galleries"] = total_galleries.group(1) if total_galleries else "N/A"
                        
                        # Rank
                        rank_tag = model_row.find("td", class_="categoryNoLink")
                        model_info["rank"] = rank_tag.find("b").get_text(strip=True) if rank_tag and rank_tag.find("b") else "N/A"
                        
                        # Match Percentage
                        match = re.search(r"\b(\d+%)\s*Match\b", model_row.get_text(strip=True))
                        model_info["match_percentage"] = match.group(1) if match else "N/A"
                        
                        # Alias
                        alias_tag = model_row.find("font", size="1")
                        alias_text = alias_tag.get_text(strip=True) if alias_tag else ""
                        alias_match = re.search(r"Alias: (.+)", alias_text)
                        model_info["alias"] = alias_match.group(1) if alias_match else "None"
                        
                        # Thumbnail

                        thumbnail_match = re.search(r"modelThumbnailLong\('([^']+)',\s*'", model_row.find('a', class_='categoryLink').get('onmouseover', '') if model_row.find('a', class_='categoryLink') else '')
                        model_info["thumbnail"] = self._make_absolute_url(thumbnail_match.group(1)) if thumbnail_match else "N/A"
                        
                        items.append(model_info)
                    except Exception as e:
                        continue

        # Extract Scenes (Pictures and Videos)
        if search_type in ["all", "galleries", "pictures", "videos"]:
            scene_section = soup.find_all("div", class_=re.compile(r"mainBlockBorder(Vid)?"))
            for scene in scene_section:
                try:
                    scene_info = {}
                    
                    # Determine if it's a picture or video
                    scene_info["type"] = "video" if scene.find_parent("div", class_="mainBlockBorderVid") else "picture"
                    
                    # Scene Title and URL
                    title_link = scene.find("a", class_="MainBlockItem2")
                    scene_info["title"] = title_link.get_text(strip=True) if title_link else "N/A"
                    scene_info["scene_url"] = self._make_absolute_url(title_link["href"]) if title_link else "N/A"
                    
                    # Thumbnail
                    thumbnail = scene.find("img")
                    scene_info["thumbnail"] = self._make_absolute_url(thumbnail["src"]) if thumbnail else "N/A"
                    
                    # Associated Model
                    model_link = scene.find("a", href=re.compile(r"/models/id_\d+_.+\.html"))
                    scene_info["model"] = model_link.get_text(strip=True) if model_link else "N/A"
                    scene_info["model_url"] = self._make_absolute_url(model_link["href"]) if model_link else "N/A"
                    
                    items.append(scene_info)
                except Exception as e:
                    continue

        return items

    def fetch_pornstar_information(self, model_id: Union[str, None] = None) -> dict:
        """
        Extract comprehensive information about a pornstar from their Barelist profile page.

        Args:
            model_id (str, optional): Model ID (e.g., '13513') or full URL of the model page
                (e.g., 'https://www.barelist.com/models/id_13513_Abella_Danger.html').

        Returns:
            dict: A dictionary containing pornstar metadata, or error details if the request fails.
        """
        if not model_id:
            return {'message': 'No model ID or URL provided', 'code': 400}

        if 'http' in model_id or 'www' in model_id:
            model_url = model_id
            model_id_match = re.search(r'id_(\d+)_', model_url)
            model_id = model_id_match.group(1) if model_id_match else model_id
        else:
            model_url = f"{self.BASE_URL}/models/id_{model_id}_.html"

        try:
            response = requests.get(model_url, headers=self.headers, proxies=self.proxies, timeout=10)
            if response.status_code != 200:
                return {'message': f'Failed to fetch model page: HTTP {response.status_code}', 'code': response.status_code}
        except requests.RequestException as e:
            return {'message': f'Failed to fetch model page: {str(e)}', 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')
        model_info = {}

        # Extract Name
        name_tag = soup.find("h1", itemprop="name")
        model_info["name"] = name_tag.get_text(strip=True) if name_tag else "N/A"

        # Extract Alias
        alias_tag = soup.find("h2", itemprop="nickname")
        model_info["alias"] = alias_tag.get_text(strip=True) if alias_tag else "None"

        # Extract Profile Picture
        profile_img = soup.find("img", itemprop="image")
        model_info["profile_picture"] = self._make_absolute_url(profile_img["src"]) if profile_img else "N/A"

        # Extract Model Stats
        stats_table = soup.find("table", class_="cp").find("td", class_="cp-c").find("table")
        if stats_table:
            model_info["career"] = stats_table.find("span", id="label_career").get_text(strip=True) if stats_table.find("span", id="label_career") else "N/A"
            model_info["ethnicity"] = stats_table.find("span", id="label_race").get_text(strip=True) if stats_table.find("span", id="label_race") else "N/A"
            model_info["country"] = stats_table.find("span", id="label_country").get_text(strip=True) if stats_table.find("span", id="label_country") else "N/A"
            model_info["birthday"] = stats_table.find("span", id="label_birthday").get_text(strip=True) if stats_table.find("span", id="label_birthday") else "N/A"
            model_info["hair_color"] = stats_table.find("span", id="label_hair").get_text(strip=True) if stats_table.find("span", id="label_hair") else "N/A"
            model_info["height"] = stats_table.find("span", id="label_height").get_text(strip=True) if stats_table.find("span", id="label_height") else "N/A"
            model_info["weight"] = stats_table.find("span", id="label_weight").get_text(strip=True) if stats_table.find("span", id="label_weight") else "N/A"
            model_info["bust_size"] = stats_table.find("span", id="label_bust").get_text(strip=True) if stats_table.find("span", id="label_bust") else "N/A"
        else:
            model_info["career"] = model_info["ethnicity"] = model_info["country"] = model_info["birthday"] = model_info["hair_color"] = model_info["height"] = model_info["weight"] = model_info["bust_size"] = "N/A"

        # Extract Rank, Total Links, and Added Date
        stats_section = soup.find(string="Model Stats")
        if stats_section:
            stats_block = stats_section.find_parent("td")
            model_info["rank"] = stats_block.find("span", id="label_rank").get_text(strip=True) if stats_block.find("span", id="label_rank") else "N/A"
            total_links = stats_block.find(string=re.compile(r"Links:\s*\d+"))
            model_info["total_links"] = re.search(r"Links:\s*(\d+)", total_links).group(1) if total_links else "N/A"
            added_date = stats_block.find(string=re.compile(r"Added:\s*[\d/]+"))
            model_info["added_date"] = re.search(r"Added:\s*([^\n]+)", added_date).group(1).strip() if added_date else "N/A"
        else:
            model_info["rank"] = model_info["total_links"] = model_info["added_date"] = "N/A"

        # Extract Biography
        bio_tag = soup.find("span", id="label_bio")
        model_info["biography"] = bio_tag.get_text(strip=True) if bio_tag else "N/A"

        # Extract Social Media Posts
        social_posts = []
        social_section = soup.find("div", id="newsticker-demo")
        if social_section:
            for post in social_section.find_all("li"):
                try:
                    text = post.find("div", class_="info").contents[0].strip()
                    timestamp = post.find("span", class_="cat").get_text(strip=True) if post.find("span", class_="cat") else "N/A"
                    media_url = None
                    media_link = post.find("a", href=re.compile(r"pic\.twitter\.com"))
                    if media_link:
                        media_url = media_link["href"]
                    social_posts.append({
                        "text": text,
                        "timestamp": timestamp,
                        "media_url": media_url if media_url else "N/A"
                    })
                except Exception:
                    continue
        model_info["social_posts"] = social_posts

        # Extract Galleries
        galleries = []
        gallery_sections = soup.find_all("table", id=["DataGrid1", "DataGrid4"])
        for section in gallery_sections:
            for row in section.find_all("tr"):
                try:
                    link = row.find("a", href=re.compile(r"(gal_|video_|/gallery/)"))
                    if not link:
                        continue
                    title = link.get_text(strip=True)
                    gallery_url = self._make_absolute_url(link["href"])
                    gallery_type = "video" if "sprite-video" in [div["class"][0] for div in row.find_all("div", class_=re.compile(r"sprite-"))] else "picture"
                    galleries.append({
                        "title": title,
                        "url": gallery_url,
                        "type": gallery_type,
                        "likes": "N/A"  # Likes not consistently available in provided HTML
                    })
                except Exception:
                    continue
        model_info["galleries"] = galleries

        # Extract Visitor Comments
        comments = []
        comment_section = soup.find("table", id="DataGrid2")
        if comment_section:
            for comment in comment_section.find_all("tr", recursive=False):
                try:
                    comment_table = comment.find("table")
                    if not comment_table:
                        continue
                    text = comment_table.find("td", class_="combinedTxtPadSMLa").get_text(strip=True)
                    author_timestamp = comment_table.find("td", class_="combinedTxtPadSML2a").get_text(strip=True)
                    author = re.search(r"Posted by:\s*([^\n]+)\s*on", author_timestamp).group(1).strip() if re.search(r"Posted by:\s*([^\n]+)\s*on", author_timestamp) else "Anonymous"
                    timestamp = re.search(r"on\s*([^\n]+)", author_timestamp).group(1).strip() if re.search(r"on\s*([^\n]+)", author_timestamp) else "N/A"
                    comments.append({
                        "author": author,
                        "timestamp": timestamp,
                        "text": text
                    })
                except Exception:
                    continue
        model_info["comments"] = comments

        # Extract Suggested Models
        suggested_models = []
        suggested_section = soup.find(string="Suggested Models")
        if suggested_section:
            suggested_block = suggested_section.find_parent("table").find_next("table")
            for model in suggested_block.find_all("a", href=re.compile(r"/models/id_\d+_.+\.html")):
                try:
                    suggested_models.append({
                        "name": model.get_text(strip=True),
                        "url": self._make_absolute_url(model["href"])
                    })
                except Exception:
                    continue
        model_info["suggested_models"] = suggested_models

        model_info["url"] = model_url
        return model_info