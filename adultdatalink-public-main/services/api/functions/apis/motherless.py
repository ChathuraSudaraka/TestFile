import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
from urllib.parse import urlencode
import re
import json

from ..tools import parse_views

class MotherlessApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://motherless.com"
        self.headers = headers 

        self.headers["Referer"] = "https://motherless.com"
        self.headers["DNT"] = "1"
        self.headers["Sec-Fetch-Site"] = "same-origin"
        self.headers["Sec-Fetch-Mode"] = "navigate"
        self.headers["Sec-Fetch-User"] = "?1"
        self.headers["Sec-Fetch-Dest"] = "document"

        self.proxies = proxies

    def _is_excluded_url(self, url: str) -> bool:
        """
        Check if a URL contains excluded domains (nudevista.com or efukt.com).

        Args:
            url (str): The URL to check.

        Returns:
            bool: True if the URL contains an excluded domain, False otherwise.
        """
        if not url or url == 'N/A':
            return False
        return 'nudevista.com' in url.lower() or 'efukt.com' in url.lower()

    def scrape_search(self, search_query: str, params: Dict[str, str] = None) -> List[Dict[str, Union[str, int, List[str]]]]:
        """
        Scrape search results from Motherless for a given query with optional filters, excluding items with URLs containing nudevista.com or efukt.com.

        Args:
            search_query (str): The search query to scrape (e.g., "boobs").
            params (Dict[str, str]): Additional query parameters (e.g., media_type, range, size, sort, page).

        Returns:
            List[Dict[str, Union[str, int, List[str]]]]: A list of dictionaries containing media details.
        """
        try:
            # Construct the search URL with query parameters
            media_type = params.get('media_type', '')  # videos, images, or galleries
            url = f"{self.BASE_URL}/term/{media_type}/{search_query}" if media_type else f"{self.BASE_URL}/term/{search_query}"
            query_params = {k: v for k, v in params.items() if k not in ['route', 'search_query', 'media_type'] and v is not None}
            if query_params:
                url += f"?{urlencode(query_params)}"

            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            results = []
            thumb_containers = soup.select('div.content-inner div.thumb-container')

            for container in thumb_containers:
                media_data = {}
                thumb = container.select_one('div.desktop-thumb')

                # Determine media type
                media_type = 'video' if 'video' in container.get('class', []) else \
                             'image' if 'image' in container.get('class', []) else \
                             'gallery' if 'gallery-container' in container.get('class', []) else 'unknown'
                media_data['media_type'] = media_type

                # Extract URL (href from img-container)
                link_tag = thumb.select_one('a.img-container')
                media_data['url'] = link_tag['href'] if link_tag else 'N/A'
                if media_data['url'] != 'N/A' and not media_data['url'].startswith('http'):
                    media_data['url'] = f"{self.BASE_URL}{media_data['url']}"

                # Extract title
                title_tag = container.select_one('div.captions a.caption.title') or \
                           container.select_one('div.gallery-captions a.gallery-data span.title')
                media_data['title'] = title_tag.text.strip() if title_tag else 'N/A'

                # Extract thumbnail
                thumb_img = thumb.select_one('img.static')
                media_data['thumbnail'] = thumb_img['src'] if thumb_img else 'N/A'

                # Extract GIF URL (for videos)
                gif_img = thumb.select_one('img.tr-placeholder')
                media_data['gif_url'] = gif_img['src'] if gif_img and gif_img['src'].endswith('.gif') else 'N/A'

                # Extract duration (only for videos)
                duration_tag = thumb.select_one('span.size')
                media_data['duration'] = duration_tag.text.strip() if duration_tag and media_type == 'video' else 'N/A'

                # Extract views
                view_tag = container.select_one('div.captions span.hits span.value') or \
                          container.select_one('div.gallery-captions span.hits span.value')
                if view_tag:
                    view_text = view_tag.text.strip()
                    media_data['views'] = parse_views(view_text)
                else:
                    media_data['views'] = 0

                # Extract uploader
                uploader_tag = container.select_one('div.captions a.uploader')
                media_data['uploader'] = uploader_tag.text.strip() if uploader_tag else 'N/A'

                # Gallery-specific data
                if media_type == 'gallery':
                    info_tag = container.select_one('div.gallery-captions span.info')
                    if info_tag:
                        video_count = info_tag.select_one('span:nth-child(1)')
                        image_count = info_tag.select_one('span:nth-child(3)')
                        media_data['video_count'] = int(video_count.text.split()[0]) if video_count else 0
                        media_data['image_count'] = int(image_count.text.split()[0]) if image_count else 0
                    else:
                        media_data['video_count'] = 0
                        media_data['image_count'] = 0

                    # Extract additional thumbnails
                    extra_thumbs = container.select('div.gallery-extra-thumbs img.static')
                    media_data['extra_thumbnails'] = [img['src'] for img in extra_thumbs] if extra_thumbs else []
                else:
                    media_data['video_count'] = 0
                    media_data['image_count'] = 0
                    media_data['extra_thumbnails'] = []

                # Filter out items with excluded URLs
                # if (self._is_excluded_url(media_data['url']) or
                #     self._is_excluded_url(media_data['thumbnail']) or
                #     self._is_excluded_url(media_data['gif_url']) or
                #     any(self._is_excluded_url(thumb) for thumb in media_data['extra_thumbnails'])):
                #     continue  # Skip this item if any URL contains nudevista.com or efukt.com

                results.append(media_data)

            return results

        except requests.RequestException as e:
            print(f"Error fetching search results: {e}")
            return []
        except Exception as e:
            print(f"Error parsing search results: {e}")
            return []

    def scrape_video(self, video_id: str) -> Dict[str, Union[str, int, List[Dict], Dict[str, str]]]:
        """
        Scrape detailed information for a specific video on Motherless.

        Args:
            video_id (str): The video identifier (e.g., '0023E70') or full URL (e.g., 'https://motherless.com/0023E70').

        Returns:
            Dict[str, Union[str, int, List[Dict], Dict[str, str]]]: A dictionary containing video details.
        """
        try:
            # Normalize video_id to extract codename if a full URL is provided
            if video_id.startswith('http'):
                url = video_id
            else:
                url = f"{self.BASE_URL}/{video_id}"

            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            video_data = {}

            # Extract video URLs (multiple resolutions)
            video_element = soup.select_one('div.mediaspace-video-wrapper video')
            source_elements = video_element.select('source')
            if len(source_elements) > 1:
                video_data['video_urls'] = {
                    elem.get('res', 'unknown'): elem['src']
                    for elem in source_elements
                    if elem.get('src') and not self._is_excluded_url(elem['src'])
                }
            else:
                video_data['video_urls'] = {
                    video_element.get('data-quality', 'default'): elem['src']
                    for elem in source_elements
                    if elem.get('src') and not self._is_excluded_url(elem['src'])
                }

            # Extract title
            title_tag = soup.select_one('div.media-meta-title h1')
            video_data['title'] = title_tag.text.strip() if title_tag else 'N/A'

            # Extract poster image (thumbnail)
            video_elem = soup.select_one('div.mediaspace-video-wrapper video')
            video_data['poster_image'] = video_elem.get('data-poster', 'N/A') if video_elem else 'N/A'
            if self._is_excluded_url(video_data['poster_image']):
                video_data['poster_image'] = 'N/A'

            # Extract views
            views_tag = soup.select_one('div.media-meta-stats span.count:nth-child(1)')
            if views_tag:
                view_text = views_tag.text.strip().replace(',', '').replace(' Views', '')
                video_data['views'] = parse_views(view_text)
            else:
                video_data['views'] = 0

            # Extract poster (uploader) and poster URL
            poster_tag = soup.select_one('div.media-meta-member a.pop.plain')
            video_data['poster'] = poster_tag.select_one('span.username').text.strip() if poster_tag else 'N/A'
            video_data['poster_url'] = f"{self.BASE_URL}{poster_tag['href']}" if poster_tag and poster_tag.get('href') else 'N/A'
            if self._is_excluded_url(video_data['poster_url']):
                video_data['poster_url'] = 'N/A'

            # Extract poster subscribers
            subscribers_tag = soup.select_one('div.meta-meber-right span.count')
            video_data['poster_subscribers'] = parse_views(subscribers_tag.text.strip().replace(',', '')) if subscribers_tag else 0

            # Extract tags
            tags = soup.select('div.media-meta-tags h4 a.pop')
            video_data['tags'] = [tag.text.strip() for tag in tags] if tags else []

            # Extract comments
            comments = soup.select('div.media-comment')
            video_data['comments'] = [
                {
                    'username': comment.select_one('h4 a.plain.pop').text.strip() if comment.select_one('h4 a.plain.pop') else 'N/A',
                    'avatar': comment.select_one('img.avatar').get('src', 'N/A') if comment.select_one('img.avatar') else 'N/A',
                    'text': comment.select_one('div.media-comment-text').text.strip() if comment.select_one('div.media-comment-text') else 'N/A',
                    'timestamp': comment.select_one('div.media-comment-meta').text.strip() if comment.select_one('div.media-comment-meta') else 'N/A'
                }
                for comment in comments
                if not self._is_excluded_url(comment.select_one('img.avatar').get('src', '') if comment.select_one('img.avatar') else '')
            ] if comments else []

            # Extract quickies (from JavaScript variable _quickies)
            quickies_script = soup.find('script', string=re.compile(r'var _quickies ='))
            quickies = []
            if quickies_script:
                quickies_match = re.search(r'var _quickies = (\[.*?\]);', quickies_script.string, re.DOTALL)
                if quickies_match:
                    quickies_data = json.loads(quickies_match.group(1))
                    quickies = [
                        {
                            'title': item['title'],
                            'url': item['url'],
                            'thumbnail': item['thumb']
                        }
                        for item in quickies_data
                        if not self._is_excluded_url(item['url']) and not self._is_excluded_url(item['thumb'])
                    ]
            video_data['quickies'] = quickies

            # Extract related media (videos from Favorited Media)
            related_videos = soup.select('div.jumplinks-favorites div.thumb-container.video')
            video_data['related_videos'] = [
                {
                    'title': video.select_one('a.caption.title').text.strip() if video.select_one('a.caption.title') else 'N/A',
                    'url': f"{self.BASE_URL}{video.select_one('a.img-container')['href']}" if video.select_one('a.img-container') else 'N/A',
                    'thumbnail': video.select_one('img.static').get('src', 'N/A') if video.select_one('img.static') else 'N/A',
                    'duration': video.select_one('span.size').text.strip() if video.select_one('span.size') else 'N/A',
                    'views': parse_views(video.select_one('span.hits span.value').text.strip()) if video.select_one('span.hits span.value') else 0
                }
                for video in related_videos
                if not self._is_excluded_url(video.select_one('a.img-container').get('href', '') if video.select_one('a.img-container') else '') and
                   not self._is_excluded_url(video.select_one('img.static').get('src', '') if video.select_one('img.static') else '')
            ] if related_videos else []

            # Extract related galleries (from Related Galleries and Random Galleries)
            related_galleries = soup.select('div.media-related-galleries div.thumb-container.gallery-container, div.media-linked-galleries div.thumb-container.gallery-container')
            video_data['related_galleries'] = [
                {
                    'title': gallery.select_one('a.gallery-data span.title').text.strip() if gallery.select_one('a.gallery-data span.title') else 'N/A',
                    'url': f"{self.BASE_URL}{gallery.select_one('a.img-container')['href']}" if gallery.select_one('a.img-container') else 'N/A',
                    'thumbnail': gallery.select_one('img.static').get('src', 'N/A') if gallery.select_one('img.static') else 'N/A',
                    'uploads': f"{gallery.select_one('span.info span:nth-child(1)').text.strip()} / {gallery.select_one('span.info span:nth-child(3)').text.strip()}" if gallery.select_one('span.info') else 'N/A',
                    'video_count': parse_views(gallery.select_one('span.info span:nth-child(1)').text.split()[0]) if gallery.select_one('span.info span:nth-child(1)') else 0,
                    'image_count': parse_views(gallery.select_one('span.info span:nth-child(3)').text.split()[0]) if gallery.select_one('span.info span:nth-child(3)') else 0,
                    'extra_thumbnails': [img.get('src', 'N/A') for img in gallery.select('div.gallery-extra-thumbs img.static') if not self._is_excluded_url(img.get('src', ''))]
                }
                for gallery in related_galleries
                if not self._is_excluded_url(gallery.select_one('a.img-container').get('href', '') if gallery.select_one('a.img-container') else '') and
                   not self._is_excluded_url(gallery.select_one('img.static').get('src', '') if gallery.select_one('img.static') else '')
            ] if related_galleries else []

            # Extract related groups (from Related Groups)
            related_groups = soup.select('div.group-minibio')
            video_data['related_groups'] = [
                {
                    'title': group.select_one('a.media-group-title').text.strip() if group.select_one('a.media-group-title') else 'N/A',
                    'url': f"{self.BASE_URL}{group.select_one('a.media-group-title')['href']}" if group.select_one('a.media-group-title') else 'N/A',
                    'thumbnail': group.select_one('img').get('src', 'N/A') if group.select_one('img') else 'N/A',
                    'uploads': group.select_one('div.group-media').text.strip() if group.select_one('div.group-media') else 'N/A',
                    'video_count': 0,  # Groups don't provide video/image counts in this context
                    'image_count': 0,
                    'extra_thumbnails': []  # Groups don't have extra thumbnails
                }
                for group in related_groups
                if not self._is_excluded_url(group.select_one('a.media-group-title').get('href', '') if group.select_one('a.media-group-title') else '') and
                   not self._is_excluded_url(group.select_one('img').get('src', '') if group.select_one('img') else '')
            ] if related_groups else []

            return video_data

        except requests.RequestException as e:
            print(f"Error fetching video page: {e}")
            return {}
        except Exception as e:
            print(f"Error parsing video page: {e}")
            return {}

    def scrape_galleries(self, gallery_type: str = "normal", page: int = 1) -> List[Dict[str, Union[str, int, List[str]]]]:
        """
        Scrape galleries from Motherless based on the specified type and page.

        Args:
            gallery_type (str): The type of galleries to fetch ('normal', 'recent', 'created', 'viewed', 'favorited', 'commented').
            page (int): The page number for pagination (default: 1).

        Returns:
            List[Dict[str, Union[str, int, List[str]]]]: A list of dictionaries containing gallery details.
        """
        try:
            # Map gallery types to their respective URLs
            gallery_types = {
                "normal": "galleries",
                "recent": "galleries/updated",
                "created": "galleries/created",
                "viewed": "galleries/viewed",
                "favorited": "galleries/favorited",
                "commented": "galleries/commented"
            }
            if gallery_type not in gallery_types:
                gallery_type = "normal"
            
            url = f"{self.BASE_URL}/{gallery_types[gallery_type]}"
            if page > 1:
                url += f"?page={page}"

            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            galleries = []
            thumb_containers = soup.select('div.content-inner div.thumb-container.gallery-container')

            for container in thumb_containers:
                gallery_data = {}
                thumb = container.select_one('div.desktop-thumb')

                # Extract title
                title_tag = container.select_one('a.gallery-data span.title')
                gallery_data['title'] = title_tag.text.strip() if title_tag else 'N/A'

                # Extract URL
                link_tag = thumb.select_one('a.img-container')
                gallery_data['url'] = f"{self.BASE_URL}{link_tag['href']}" if link_tag else 'N/A'

                # Extract thumbnail
                thumb_img = thumb.select_one('img.static')
                gallery_data['thumbnail'] = thumb_img['src'] if thumb_img else 'N/A'

                # Extract video and image counts
                info_tag = container.select_one('span.info')
                if info_tag:
                    video_count = info_tag.select_one('span:nth-child(1)')
                    image_count = info_tag.select_one('span:nth-child(3)')
                    gallery_data['video_count'] = parse_views(video_count.text.split()[0]) if video_count else 0
                    gallery_data['image_count'] = parse_views(image_count.text.split()[0]) if image_count else 0
                    gallery_data['uploads'] = f"{video_count.text.strip()} / {image_count.text.strip()}" if video_count and image_count else 'N/A'
                else:
                    gallery_data['video_count'] = 0
                    gallery_data['image_count'] = 0
                    gallery_data['uploads'] = 'N/A'

                # Extract extra thumbnails
                extra_thumbs = container.select('div.gallery-extra-thumbs img.static')
                gallery_data['extra_thumbnails'] = [img['src'] for img in extra_thumbs if not self._is_excluded_url(img['src'])] if extra_thumbs else []

                # Filter out items with excluded URLs
                if (self._is_excluded_url(gallery_data['url']) or
                    self._is_excluded_url(gallery_data['thumbnail']) or
                    any(self._is_excluded_url(thumb) for thumb in gallery_data['extra_thumbnails'])):
                    continue

                galleries.append(gallery_data)

            return galleries

        except requests.RequestException as e:
            print(f"Error fetching galleries: {e}")
            return []
        except Exception as e:
            print(f"Error parsing galleries: {e}")
            return []

    def scrape_gallery_details(self, gallery_id: str) -> Dict[str, Union[str, int, List[Dict]]]:
        """
        Scrape detailed information for a specific gallery on Motherless.

        Args:
            gallery_id (str): The gallery identifier (e.g., 'G6947167') or full URL (e.g., 'https://motherless.com/G6947167').

        Returns:
            Dict[str, Union[str, int, List[Dict]]]: A dictionary containing gallery details.
        """
        try:
            # Normalize gallery_id to extract codename if a full URL is provided
            if gallery_id.startswith('http'):
                gallery_id = gallery_id.split('/')[-1]
            url = f"{self.BASE_URL}/{gallery_id}"

            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            gallery_data = {}

            # Extract title
            title_tag = soup.select_one('div.gallery-title h2#view-upload-title')
            gallery_data['title'] = title_tag.text.strip() if title_tag else 'N/A'

            # Extract URL
            gallery_data['url'] = url

            # Extract avatar
            avatar_tag = soup.select_one('div.gallery-avatar img')
            gallery_data['avatar'] = avatar_tag['src'] if avatar_tag else 'N/A'
            if self._is_excluded_url(gallery_data['avatar']):
                gallery_data['avatar'] = 'N/A'

            # Extract views, favorites, and uploads
            stats = soup.select('div.gallery-meta-stats span')
            gallery_data['views'] = 0
            gallery_data['favorites'] = 0
            gallery_data['uploads'] = 0
            for stat in stats:
                text = stat.text.strip().replace(',', '')
                if 'Views' in text:
                    if 'K' in text:
                        gallery_data['views'] = int(float(text.replace(' Views', '').replace('K', '')) * 1000)
                    elif 'M' in text:
                        gallery_data['views'] = int(float(text.replace(' Views', '').replace('M', '')) * 1000000)
                    else:
                        gallery_data['views'] = int(text.replace(' Views', '')) if text.replace(' Views', '').isdigit() else 0
                elif 'Favorites' in text:
                    gallery_data['favorites'] = int(text.replace(' Favorites', '')) if text.replace(' Favorites', '').isdigit() else 0
                elif 'Uploads' in text:
                    gallery_data['uploads'] = int(text.replace(' Uploads', '')) if text.replace(' Uploads', '').isdigit() else 0

            # Extract uploader and uploader URL
            uploader_tag = soup.select_one('div.gallery-meta-member a.plain')
            gallery_data['uploader'] = uploader_tag.text.strip() if uploader_tag else 'N/A'
            gallery_data['uploader_url'] = f"{self.BASE_URL}{uploader_tag['href']}" if uploader_tag and uploader_tag.get('href') else 'N/A'
            if self._is_excluded_url(gallery_data['uploader_url']):
                gallery_data['uploader_url'] = 'N/A'

            # Extract images
            images = soup.select('div.content-wrapper.ml-masonry-images div.thumb-container.image')
            gallery_data['images'] = [
                {
                    'title': image.select_one('a.caption.title').text.strip() if image.select_one('a.caption.title') else 'N/A',
                    'url': f"{self.BASE_URL}{image.select_one('a.img-container')['href']}" if image.select_one('a.img-container') else 'N/A',
                    'thumbnail': image.select_one('img.static').get('src', 'N/A') if image.select_one('img.static') else 'N/A',
                    'views': int(float(image.select_one('span.hits span.value').text.strip().replace('K', '')) * 1000) if image.select_one('span.hits span.value') and 'K' in image.select_one('span.hits span.value').text else
                            int(image.select_one('span.hits span.value').text.strip()) if image.select_one('span.hits span.value') and image.select_one('span.hits span.value').text.strip().isdigit() else 0,
                    'uploader': image.select_one('a.uploader').text.strip() if image.select_one('a.uploader') else 'N/A'
                }
                for image in images
                if not self._is_excluded_url(image.select_one('a.img-container').get('href', '') if image.select_one('a.img-container') else '') and
                   not self._is_excluded_url(image.select_one('img.static').get('src', '') if image.select_one('img.static') else '')
            ] if images else []

            # Extract videos
            videos = soup.select('div.content-wrapper div.thumb-container.video')
            gallery_data['videos'] = [
                {
                    'title': video.select_one('a.caption.title').text.strip() if video.select_one('a.caption.title') else 'N/A',
                    'url': f"{self.BASE_URL}{video.select_one('a.img-container')['href']}" if video.select_one('a.img-container') else 'N/A',
                    'thumbnail': video.select_one('img.static').get('src', 'N/A') if video.select_one('img.static') else 'N/A',
                    'duration': video.select_one('span.size').text.strip() if video.select_one('span.size') else 'N/A',
                    'views': int(float(video.select_one('span.hits span.value').text.strip().replace('K', '')) * 1000) if video.select_one('span.hits span.value') and 'K' in video.select_one('span.hits span.value').text else
                            int(video.select_one('span.hits span.value').text.strip()) if video.select_one('span.hits span.value') and video.select_one('span.hits span.value').text.strip().isdigit() else 0,
                    'uploader': video.select_one('a.uploader').text.strip() if video.select_one('a.uploader') else 'N/A'
                }
                for video in videos
                if not self._is_excluded_url(video.select_one('a.img-container').get('href', '') if video.select_one('a.img-container') else '') and
                   not self._is_excluded_url(video.select_one('img.static').get('src', '') if video.select_one('img.static') else '')
            ] if videos else []

            # Extract comments
            comments = soup.select('div.media-comment')
            gallery_data['comments'] = [
                {
                    'username': comment.select_one('h4 a.plain.pop').text.strip() if comment.select_one('h4 a.plain.pop') else 'N/A',
                    'avatar': comment.select_one('img.avatar').get('src', 'N/A') if comment.select_one('img.avatar') else 'N/A',
                    'text': comment.select_one('div.media-comment-text').text.strip() if comment.select_one('div.media-comment-text') else 'N/A',
                    'timestamp': comment.select_one('div.media-comment-meta').text.strip() if comment.select_one('div.media-comment-meta') else 'N/A'
                }
                for comment in comments
                if not self._is_excluded_url(comment.select_one('img.avatar').get('src', '') if comment.select_one('img.avatar') else '')
            ] if comments else []

            return gallery_data

        except requests.RequestException as e:
            print(f"Error fetching gallery page: {e}")
            return {}
        except Exception as e:
            print(f"Error parsing gallery page: {e}")
            return {}

    def scrape_images(self, image_type: str = "default", page: int = 1) -> List[Dict[str, Union[str, int]]]:
        """
        Scrape images from Motherless based on the specified type and page.

        Args:
            image_type (str): The type of images to fetch ('default', 'recent', 'live', 'favorited', 'viewed', 'commented', 'popular', 'archives').
            page (int): The page number for pagination (default: 1).

        Returns:
            List[Dict[str, Union[str, int]]]: A list of dictionaries containing image details.
        """
        try:
            # Map image types to their respective URLs
            image_types = {
                "default": "images",
                "recent": "images/recent",
                "live": "live/images",
                "favorited": "images/favorited",
                "viewed": "images/viewed",
                "commented": "images/commented",
                "popular": "images/popular",
                "archives": "images/archives"
            }
            if image_type not in image_types:
                image_type = "default"
            
            url = f"{self.BASE_URL}/{image_types[image_type]}"
            if page > 1:
                url += f"?page={page}"

            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            images = []
            thumb_containers = soup.select('div.content-inner div.thumb-container.image')

            for container in thumb_containers:
                image_data = {}
                thumb = container.select_one('div.desktop-thumb')

                # Extract title
                title_tag = container.select_one('a.caption.title')
                image_data['title'] = title_tag.text.strip() if title_tag else 'N/A'

                # Extract URL
                link_tag = thumb.select_one('a.img-container')
                image_data['url'] = link_tag['href'] if link_tag else 'N/A'

                # Extract thumbnail
                thumb_img = thumb.select_one('img.static')
                image_data['thumbnail'] = thumb_img['src'] if thumb_img else 'N/A'

                # Extract views
                views_tag = container.select_one('span.hits span.value')
                if views_tag:
                    view_text = views_tag.text.strip().replace(',', '')
                    if 'K' in view_text:
                        image_data['views'] = int(float(view_text.replace('K', '')) * 1000)
                    elif 'M' in view_text:
                        image_data['views'] = int(float(view_text.replace('M', '')) * 1000000)
                    else:
                        image_data['views'] = int(view_text) if view_text.isdigit() else 0
                else:
                    image_data['views'] = 0

                # Extract uploader and uploader URL
                uploader_tag = container.select_one('a.uploader')
                image_data['uploader'] = uploader_tag.text.strip() if uploader_tag else 'N/A'
                image_data['uploader_url'] = f"{self.BASE_URL}{uploader_tag['href']}" if uploader_tag and uploader_tag.get('href') else 'N/A'
                if self._is_excluded_url(image_data['uploader_url']):
                    image_data['uploader_url'] = 'N/A'

                # Filter out items with excluded URLs
                if (self._is_excluded_url(image_data['url']) or
                    self._is_excluded_url(image_data['thumbnail'])):
                    continue

                images.append(image_data)

            return images

        except requests.RequestException as e:
            print(f"Error fetching images: {e}")
            return []
        except Exception as e:
            print(f"Error parsing images: {e}")
            return []

    def scrape_image_details(self, image_id: str) -> Dict[str, Union[str, int, List[Dict]]]:
        """
        Scrape detailed information for a specific image on Motherless.

        Args:
            image_id (str): The image identifier (e.g., 'C0FAB83') or full URL (e.g., 'https://motherless.com/C0FAB83').

        Returns:
            Dict[str, Union[str, int, List[Dict]]]: A dictionary containing image details.
        """
        try:
            # Normalize image_id to extract codename if a full URL is provided
            if image_id.startswith('http'):
                image_id = image_id.split('/')[-1]
            url = f"{self.BASE_URL}/{image_id}"

            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            image_data = {}

            # Extract title
            title_tag = soup.select_one('div.media-meta-title h1')
            image_data['title'] = title_tag.text.strip() if title_tag else 'N/A'

            # Extract URL
            image_data['url'] = url

            # Extract image URL
            image_elem = soup.select_one('div#mediaspace-image-wrapper img#motherless-media-image')
            image_data['image_url'] = image_elem['src'] if image_elem else 'N/A'
            if self._is_excluded_url(image_data['image_url']):
                image_data['image_url'] = 'N/A'

            # Extract views
            views_tag = soup.select_one('div.media-meta-stats span.count:nth-child(1)')
            if views_tag:
                view_text = views_tag.text.strip().replace(',', '').replace(' Views', '')
                if 'K' in view_text:
                    image_data['views'] = int(float(view_text.replace('K', '')) * 1000)
                elif 'M' in view_text:
                    image_data['views'] = int(float(view_text.replace('M', '')) * 1000000)
                else:
                    image_data['views'] = int(view_text) if view_text.isdigit() else 0
            else:
                image_data['views'] = 0

            # Extract uploader and uploader URL
            uploader_tag = soup.select_one('div.media-meta-member a.pop.plain')
            image_data['uploader'] = uploader_tag.select_one('span.username').text.strip() if uploader_tag else 'N/A'
            image_data['uploader_url'] = f"{self.BASE_URL}{uploader_tag['href']}" if uploader_tag and uploader_tag.get('href') else 'N/A'
            if self._is_excluded_url(image_data['uploader_url']):
                image_data['uploader_url'] = 'N/A'

            # Extract uploader subscribers
            subscribers_tag = soup.select_one('div.meta-meber-right span.count')
            image_data['uploader_subscribers'] = int(subscribers_tag.text.strip().replace(',', '')) if subscribers_tag else 0

            # Extract tags
            tags = soup.select('div.media-meta-tags h4 a.pop')
            image_data['tags'] = [tag.text.strip() for tag in tags] if tags else []

            # Extract comments
            comments = soup.select('div.media-comment')
            image_data['comments'] = [
                {
                    'username': comment.select_one('h4 a.plain.pop').text.strip() if comment.select_one('h4 a.plain.pop') else 'N/A',
                    'avatar': comment.select_one('img.avatar').get('src', 'N/A') if comment.select_one('img.avatar') else 'N/A',
                    'text': comment.select_one('div.media-comment-text').text.strip() if comment.select_one('div.media-comment-text') else 'N/A',
                    'timestamp': comment.select_one('div.media-comment-meta').text.strip() if comment.select_one('div.media-comment-meta') else 'N/A'
                }
                for comment in comments
                if not self._is_excluded_url(comment.select_one('img.avatar').get('src', '') if comment.select_one('img.avatar') else '')
            ] if comments else []

            # Extract quickies (from JavaScript variable _quickies)
            quickies_script = soup.find('script', string=re.compile(r'var _quickies ='))
            quickies = []
            if quickies_script:
                quickies_match = re.search(r'var _quickies = (\[.*?\]);', quickies_script.string, re.DOTALL)
                if quickies_match:
                    quickies_data = json.loads(quickies_match.group(1))
                    quickies = [
                        {
                            'title': item['title'],
                            'url': item['url'],
                            'thumbnail': item['thumb']
                        }
                        for item in quickies_data
                        if not self._is_excluded_url(item['url']) and not self._is_excluded_url(item['thumb'])
                    ]
            image_data['quickies'] = quickies

            # Extract related videos (from Favorited Media)
            related_videos = soup.select('div.jumplinks-favorites div.thumb-container.video')
            image_data['related_videos'] = [
                {
                    'title': video.select_one('a.caption.title').text.strip() if video.select_one('a.caption.title') else 'N/A',
                    'url': f"{self.BASE_URL}{video.select_one('a.img-container')['href']}" if video.select_one('a.img-container') else 'N/A',
                    'thumbnail': video.select_one('img.static').get('src', 'N/A') if video.select_one('img.static') else 'N/A',
                    'duration': video.select_one('span.size').text.strip() if video.select_one('span.size') else 'N/A',
                    'views': int(float(video.select_one('span.hits span.value').text.strip().replace('K', '')) * 1000) if video.select_one('span.hits span.value') and 'K' in video.select_one('span.hits span.value').text else 0
                }
                for video in related_videos
                if not self._is_excluded_url(video.select_one('a.img-container').get('href', '') if video.select_one('a.img-container') else '') and
                   not self._is_excluded_url(video.select_one('img.static').get('src', '') if video.select_one('img.static') else '')
            ] if related_videos else []

            # Extract related galleries (from Related Galleries and Random Galleries)
            related_galleries = soup.select('div.media-related-galleries div.thumb-container.gallery-container, div.media-linked-galleries div.thumb-container.gallery-container')
            image_data['related_galleries'] = [
                {
                    'title': gallery.select_one('a.gallery-data span.title').text.strip() if gallery.select_one('a.gallery-data span.title') else 'N/A',
                    'url': f"{self.BASE_URL}{gallery.select_one('a.img-container')['href']}" if gallery.select_one('a.img-container') else 'N/A',
                    'thumbnail': gallery.select_one('img.static').get('src', 'N/A') if gallery.select_one('img.static') else 'N/A',
                    'uploads': f"{gallery.select_one('span.info span:nth-child(1)').text.strip()} / {gallery.select_one('span.info span:nth-child(3)').text.strip()}" if gallery.select_one('span.info') else 'N/A',
                    'video_count': int(gallery.select_one('span.info span:nth-child(1)').text.split()[0]) if gallery.select_one('span.info span:nth-child(1)') else 0,
                    'image_count': int(gallery.select_one('span.info span:nth-child(3)').text.split()[0]) if gallery.select_one('span.info span:nth-child(3)') else 0,
                    'extra_thumbnails': [img.get('src', 'N/A') for img in gallery.select('div.gallery-extra-thumbs img.static') if not self._is_excluded_url(img.get('src', ''))]
                }
                for gallery in related_galleries
                if not self._is_excluded_url(gallery.select_one('a.img-container').get('href', '') if gallery.select_one('a.img-container') else '') and
                   not self._is_excluded_url(gallery.select_one('img.static').get('src', '') if gallery.select_one('img.static') else '')
            ] if related_galleries else []

            # Extract related groups (from Related Groups)
            related_groups = soup.select('div.group-minibio')
            image_data['related_groups'] = [
                {
                    'title': group.select_one('a.media-group-title').text.strip() if group.select_one('a.media-group-title') else 'N/A',
                    'url': f"{self.BASE_URL}{group.select_one('a.media-group-title')['href']}" if group.select_one('a.media-group-title') else 'N/A',
                    'thumbnail': group.select_one('img').get('src', 'N/A') if group.select_one('img') else 'N/A',
                    'uploads': group.select_one('div.group-media').text.strip() if group.select_one('div.group-media') else 'N/A',
                    'video_count': 0,
                    'image_count': 0,
                    'extra_thumbnails': []
                }
                for group in related_groups
                if not self._is_excluded_url(group.select_one('a.media-group-title').get('href', '') if group.select_one('a.media-group-title') else '') and
                   not self._is_excluded_url(group.select_one('img').get('src', '') if group.select_one('img') else '')
            ] if related_groups else []

            return image_data

        except requests.RequestException as e:
            print(f"Error fetching image page: {e}")
            return {}
        except Exception as e:
            print(f"Error parsing image page: {e}")
            return {}
