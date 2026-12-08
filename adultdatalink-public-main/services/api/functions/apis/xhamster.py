import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
import re
import json
from datetime import datetime

from ..tools import parse_views

class XhamsterApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://xhamster.com"
        self.headers = headers if headers else {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.proxies = proxies

    def scrape_video_information(self, video_url: str = '') -> Dict[str, Union[str, dict, list]]:
        try:
            session = requests.Session()
            session.proxies = self.proxies
            session.headers.update(self.headers)
            response = session.get(video_url, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            video_info = {
                'title': 'N/A',
                'views': 'N/A',
                'rating': 'N/A',
                'tags': [],
                'author': {'name': 'N/A', 'avatar': 'N/A', 'subscribers': 'N/A', 'url': 'N/A'},
                'likes': 'N/A',
                'dislikes': 'N/A',
                'video_url': video_url,
                'embed_url': 'N/A',
                'video_qualities': {'h264': {}, 'av1': {}},
                'related_videos': [],
                'comments': [],
                'thumbnails': {},
                'orientation': 'N/A',
                'comment_count': 'N/A',
                'date_ago': 'N/A'
            }

            # === Extract initials JSON (for metadata) ===
            initials_data = None
            initials_script = soup.find('script', id='initials-script')
            if initials_script and initials_script.string:
                try:
                    json_match = re.search(r'window\.initials\s*=\s*(\{.*?\});', 
                                           initials_script.string, re.DOTALL | re.MULTILINE)
                    if json_match:
                        initials_data = json.loads(json_match.group(1))
                except Exception:
                    pass

            if not initials_data:
                return video_info  # early exit if no data

            # === Basic Metadata ===
            video_entity = initials_data.get('videoEntity', {}) or initials_data.get('videoModel', {})
            video_info['title'] = video_entity.get('title') or video_entity.get('titleLocalized', {}).get('value', 'N/A')
            video_info['views'] = str(video_entity.get('views', 'N/A'))
            video_info['rating'] = str(video_entity.get('rating', {}).get('value', 'N/A'))
            video_info['thumbnails'] = video_entity.get('thumbs', {})
            video_info['orientation'] = video_entity.get('orientation', 'straight')
            video_info['comment_count'] = str(video_entity.get('commentsCount', 'N/A'))
            video_info['date_ago'] = video_entity.get('dateAgo', 'N/A')

            video_id = video_entity.get('idHashSlug') or video_url.split('-')[-1] if '-' in video_url else ''
            video_info['embed_url'] = f"https://xhamster.com/embed/{video_id}"

            # === Tags ===
            tags = initials_data.get('videoTagsComponent', {}).get('tags', [])
            video_info['tags'] = [tag.get('name', '') for tag in tags if tag.get('name')]

            # === Author ===
            publisher = initials_data.get('commentsComponent', {}).get('commentsList', {}).get('target', {}).get('publisher', {})
            sub_model = initials_data.get('videoTagsComponent', {}).get('subscriptionModel', {})
            video_info['author'] = {
                'name': publisher.get('name') or sub_model.get('name', 'N/A'),
                'avatar': publisher.get('thumbUrl', 'N/A'),
                'subscribers': str(sub_model.get('subscribers', 'N/A')),
                'url': f"https://xhamster.com{publisher.get('pageUrl', '')}" if publisher.get('pageUrl') else 'N/A'
            }

            # === Likes / Dislikes ===
            rating = initials_data.get('ratingComponent', {}).get('ratingModel', {}) or video_entity.get('rating', {})
            video_info['likes'] = str(rating.get('likes', 'N/A'))
            video_info['dislikes'] = str(rating.get('dislikes', 'N/A'))

            # === VIDEO QUALITIES - FIXED: Prioritize noscript + no-flash ===
            qualities = {'h264': {}, 'av1': {}}

            # 1. Try noscript block (most reliable for direct mp4)
            noscript = soup.find('noscript')
            if noscript:
                video_tag = noscript.find('video')
                if video_tag and video_tag.get('src'):
                    qualities['h264']['480p'] = video_tag['src']   # usually 480p or higher

            # 2. Try no-flash fallback <a> tag
            if not qualities['h264']:
                fallback_a = soup.find('a', class_=lambda x: x and 'player-container__no-player' in str(x))
                if fallback_a and fallback_a.get('href'):
                    qualities['h264']['480p'] = fallback_a['href']

            # 3. If still nothing, fall back to xplayerSettings (encoded ones)
            if not qualities['h264']:
                xplayer = initials_data.get('xplayerSettings', {})
                sources = xplayer.get('sources', {})
                std = sources.get('standard', {})

                # h264
                for item in std.get('h264', []):
                    if isinstance(item, dict) and item.get('url'):
                        q = item.get('quality') or item.get('label') or 'unknown'
                        qualities['h264'][q] = item['url']

                # av1
                for item in std.get('av1', []):
                    if isinstance(item, dict) and item.get('url'):
                        q = item.get('quality') or item.get('label') or 'auto'
                        qualities['av1'][q] = item['url']

            video_info['video_qualities'] = qualities

            # === Related Videos ===
            related = (initials_data.get('relatedVideosComponent', {})
                       .get('videoTabInitialData', {})
                       .get('videoListProps', {})
                       .get('videoThumbProps', []))

            video_info['related_videos'] = [
                {
                    'url': v.get('pageURL', 'N/A'),
                    'thumbnail': v.get('thumbURL', 'N/A'),
                    'title': v.get('title', 'N/A'),
                    'views': str(v.get('views', 'N/A')),
                    'duration': str(v.get('duration', 'N/A'))
                }
                for v in related
            ]

            # === Comments ===
            comments_list = (initials_data.get('commentsComponent', {})
                             .get('commentsList', {})
                             .get('items', []))

            video_info['comments'] = [
                {
                    'username': c.get('author', {}).get('name', 'N/A'),
                    'url': f"https://xhamster.com{c.get('author', {}).get('pageUrl', '')}" if c.get('author', {}).get('pageUrl') else 'N/A',
                    'comment_text': c.get('text', 'N/A'),
                    'like_count': str(c.get('likes') or '0'),
                    'date_posted': datetime.fromtimestamp(c.get('created', 0)).strftime('%Y-%m-%d %H:%M:%S') 
                                   if c.get('created') else 'N/A'
                }
                for c in comments_list
            ]

            return video_info

        except Exception as e:
            print(f"Error scraping xHamster: {e}")
            return {
                'title': 'N/A',
                'views': 'N/A',
                'rating': 'N/A',
                'tags': [],
                'author': {'name': 'N/A', 'avatar': 'N/A', 'subscribers': 'N/A', 'url': 'N/A'},
                'likes': 'N/A',
                'dislikes': 'N/A',
                'video_url': video_url,
                'embed_url': 'N/A',
                'video_qualities': {'h264': {}, 'av1': {}},
                'related_videos': [],
                'comments': []
            }

    def scrape_videos(self, orientation: str = None, page: int = 1, category: str = '', quality: str = '', fps: int = None, sort: str = '', period: str = 'weekly', full_length: bool = False, min_duration: int = None, max_duration: int = None, angle: int = None, dimension: str = None) -> List[Dict]:
        """
        Scrape videos from xHamster main or filtered pages by extracting data from the <script id='initials-script'> tag.

        Parameters:
        - page: Page number for pagination (default: 1). Appended as /<page> if >1.
        - category: Category like 'hd', '4k', 'vr' (default: '' for all videos).
        - quality: Specific quality like '1080p', '1440p', '1920p' (query param). For 'hd', '4k', use category.
        - fps: FPS filter like 30, 60 (query param).
        - sort: Sort type: 'newest', 'best', 'most-viewed', 'most-commented' (default: '' for trending).
        - period: Period for sort: 'weekly' (default, 7 days), 'monthly', 'daily', 'year-2025' etc.
        - full_length: If True, add '/full-length' to URL (must be part of URL for duration query).
        - min_duration: Min duration in minutes (query param).
        - max_duration: Max duration in minutes (query param).
        - angle: For VR, like 180, 360 (query param).
        - dimension: For VR, like '2d', '3d' (query param).

        Rules for URL construction based on examples:
        - Base: https://xhamster.com/
        - Category: /hd, /4k, /vr
        - Full length: Insert /full-length after category.
        - Sort: /newest, /best/<period>, /most-viewed/<period>, /most-commented/<period>
        - If sort is present, it overrides category unless combined (e.g., /hd/newest).
        - Pagination: /<page> at the end.
        - Query params: ?quality=<>, &fps=<>, &min-duration=<>, &max-duration=<>, &angle=<>, &dimension=<>
        - Default: Trending videos (main page).
        - Best default period: weekly (by rating).

        Returns a list of video dictionaries with id, title, duration, views, thumb_url, page_url.
        """
        try:
            # Construct URL
            url_parts = [self.BASE_URL]

            if sort:
                if sort == 'newest':
                    url_parts.append('/newest')
                elif sort == 'best':
                    url_parts.append('/best/' + period)
                elif sort in ['most-viewed', 'most-commented']:
                    url_parts.append('/' + sort + '/' + period)
            else:
                if category:
                    url_parts.append('/' + category)
                else:
                    url_parts.append('/')

            if full_length:
                url_parts.append('/full-length')

            if page > 1:
                url_parts.append('/' + str(page))


            url = ''.join(url_parts)

            # Query params
            params = {}
            if quality:
                params['quality'] = quality
            if fps is not None:
                params['fps'] = str(fps)
            if min_duration is not None:
                params['min-duration'] = str(min_duration)
            if max_duration is not None:
                params['max-duration'] = str(max_duration)
            if angle is not None:
                params['angle'] = str(angle)
            if dimension:
                params['dimension'] = dimension

            if params:
                url += '?' + '&'.join([f"{k}={v}" for k, v in params.items()])

            # Fetch page
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract initials-script JSON
            initials_data = None
            initials_script = soup.find('script', id='initials-script')
            if initials_script and initials_script.string:
                try:
                    json_match = re.search(r'window\.initials\s*=\s*({.*?});', initials_script.string, re.DOTALL)
                    if json_match:
                        initials_data = json.loads(json_match.group(1))
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")

            if not initials_data:
                return []

            # Extract relevant information from JSON
            video_list_props = initials_data.get('layoutPage', {}).get('videoListProps', {})
            video_thumbs = video_list_props.get('videoThumbProps', [])

            videos = []
            for v in video_thumbs:
                videos.append({
                    'id': v.get('id'),
                    'duration': v.get('duration'),
                    'created': v.get('created'),
                    'title': v.get('title'),
                    'video_type': v.get('videoType'),
                    'page_url': v.get('pageURL'),
                    'thumb_url': v.get('thumbURL'),
                    'image_url': v.get('imageURL'),
                    'preview_thumb_url': v.get('previewThumbURL'),
                    'sprite_url': v.get('spriteURL'),
                    'trailer_url': v.get('trailerURL'),
                    'views': v.get('views'),
                })

            # Additional relevant info
            additional_info = {
                'dropdown_type': video_list_props.get('dropdownType'),
                'additional_items': video_list_props.get('additionalItems', []),
                'page': initials_data.get('page', 1),
                'statistics': initials_data.get('statistics', {}),
            }

            # Return videos with additional info if needed, but for now just videos
            return videos

        except requests.RequestException as e:
            print(f"Request error: {e}")
            return [] # Add orientation to this

    def scrape_search_videos(self, query: str, page: int = 1, orientations: List[str] = None, categories: List[str] = None, quality: str = '', fps: int = None, sort: str = 'relevance', date: str = '', full_length: bool = False, min_duration: int = None, max_duration: int = None, angle: int = None, dimension: str = None, vr_only: bool = False) -> Dict[str, Union[List[Dict], Dict]]:
        """
        Scrape search results from xHamster based on a search query with filtering options.

        Parameters:
        - query: Search term (e.g., 'boobs'). Required.
        - page: Page number for pagination (default: 1). Appended as ?page=<page> if >1.
        - orientations: List of orientations ('straight', 'gay', 'shemale'). Default: ['straight'].
        - categories: List of categories (e.g., ['en', 'american', 'big-ass']). Spaces replaced with dashes in URL.
        - quality: Video quality ('720p', '1080p', '2160p', '1440p', '1920p'). Query param.
        - fps: FPS filter (30, 60). Query param.
        - sort: Sort type ('relevance', 'newest', 'views', 'best', 'longest'). Default: 'relevance'.
        - date: Date filter ('latest', 'weekly', 'monthly', 'yearly'). Query param.
        - full_length: If True, adds 'length=full' query param.
        - min_duration: Min duration in minutes. Query param.
        - max_duration: Max duration in minutes. Query param.
        - angle: VR angle (180, 360). Query param.
        - dimension: VR dimension ('2d', '3d'). Query param.
        - vr_only: If True, sets format=vr in query param.

        URL Construction Rules:
        - Base: https://xhamster.com/search/<query>
        - Pagination: ?page=<page> if page > 1
        - Orientations: ?orientations=straight,gay,shemale (comma-separated, URL-encoded as %2C)
        - Categories: ?cats=en,american,big-ass (comma-separated, spaces replaced with dashes)
        - Quality: ?quality=720p
        - FPS: ?fps=30
        - Sort: ?sort=newest
        - Date: ?date=weekly
        - Full length: ?length=full
        - Duration: ?min-duration=2&max-duration=30
        - VR-specific: ?format=vr&angle=180&dimension=3d
        - Default: Search with 'straight' orientation, sorted by relevance

        Returns:
        - A dictionary containing:
          - videos: List of video dictionaries (id, title, duration, created, video_type, page_url, thumb_url, image_url, preview_thumb_url, sprite_url, trailer_url, views)
          - pagination: Pagination details (active, next, prev, minPage, maxPage, maxPages, pageLinkTemplate, pageLinkFirst)
          - filters: Filter settings from JSON
          - suggestions: Search suggestions (tags with plainText, link, id)
          - total_results: Total number of results
        """
        try:
            # Validate query
            if not query:
                raise ValueError("Search query is required")

            # Construct URL
            url = f"{self.BASE_URL}/search/{query.replace(' ', '+')}"

            # Query params
            params = {}
            if orientations:
                params['orientations'] = ','.join(orientations)
            if categories:
                # Replace spaces with dashes for categories
                formatted_cats = [cat.replace(' ', '-') for cat in categories]
                params['cats'] = ','.join(formatted_cats)
            if quality:
                params['quality'] = quality
            if fps is not None:
                params['fps'] = str(fps)
            if sort:
                params['sort'] = sort
            if date:
                params['date'] = date
            if full_length:
                params['length'] = 'full'
            if min_duration is not None:
                params['min-duration'] = str(min_duration)
            if max_duration is not None:
                params['max-duration'] = str(max_duration)
            if angle is not None:
                params['angle'] = str(angle)
            if dimension:
                params['dimension'] = dimension
            if vr_only:
                params['format'] = 'vr'
            if page > 1:
                params['page'] = str(page)

            if params:
                url += '?' + '&'.join([f"{k}={v}" for k, v in params.items()])

            # Fetch page
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract initials-script JSON
            initials_data = None
            initials_script = soup.find('script', id='initials-script')
            if initials_script and initials_script.string:
                try:
                    json_match = re.search(r'window\.initials\s*=\s*({.*?});', initials_script.string, re.DOTALL)
                    if json_match:
                        initials_data = json.loads(json_match.group(1))
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")

            if not initials_data:
                return {
                    'videos': [],
                    'pagination': {},
                    'filters': {},
                    'suggestions': [],
                    'total_results': 0
                }

            # Extract videos
            video_list_props = initials_data.get('searchResult', {}).get('videoThumbProps', [])
            videos = []
            for v in video_list_props:
                videos.append({
                    'id': v.get('id'),
                    'duration': v.get('duration'),
                    'created': v.get('created'),
                    'title': v.get('title'),
                    'page_url': v.get('pageURL'),
                    'thumb_url': v.get('thumbURL'),
                    'image_url': v.get('imageURL'),
                    'preview_thumb_url': v.get('previewThumbURL'),
                    'sprite_url': v.get('spriteURL'),
                    'trailer_url': v.get('trailerURL'),
                    'views': v.get('views')
                })

            # Extract pagination
            pagination = initials_data.get('pagination', {})
            pagination_info = {
                'active': pagination.get('active', 1),
                'next': pagination.get('next', 0),
                'prev': pagination.get('prev', 0),
                'minPage': pagination.get('minPage', 1),
                'maxPage': pagination.get('maxPage', 1),
                'maxPages': pagination.get('maxPages', 1),
                'pageLinkTemplate': pagination.get('pageLinkTemplate', ''),
                'pageLinkFirst': pagination.get('pageLinkFirst', '')
            }

            # Extract filters
            filters = initials_data.get('filters', {})

            # Extract search suggestions
            suggestions = []
            suggestion_tags = initials_data.get('searchVideoSuggestions', {}).get('tags', [])
            for tag in suggestion_tags:
                suggestions.append({
                    'text': tag.get('plainText', ''),
                    'link': tag.get('link', ''),
                    'id': tag.get('id')
                })

            # Extract total results
            total_results = initials_data.get('entity', {}).get('total', 0)

            return {
                'videos': videos,
                'pagination': pagination_info,
                'filters': filters,
                'suggestions': suggestions,
                'total_results': total_results
            }

        except requests.RequestException as e:
            print(f"Request error: {e}")
            return {
                'videos': [],
                'pagination': {},
                'filters': {},
                'suggestions': [],
                'total_results': 0
            }

    def scrape_pornstar_information(self, pornstar_name: str, page: int = 1) -> Dict[str, Union[Dict, List, str]]:
        """
        Scrape pornstar information from xHamster pornstar page by extracting data from the <script id='initials-script'> tag.

        Parameters:
        - pornstar_name: Name of the pornstar (e.g., 'alyx-star'). Required.
        - page: Page number for pagination (default: 1). Appended as ?page=<page> if >1.

        URL Construction Rules:
        - Base: https://xhamster.com/pornstars/<pornstar_name>
        - Pagination: ?page=<page> if page > 1.

        Returns a dictionary containing:
        - pornstar_info: Details like name, country, views, video_count, avatar, subscribers, rating.
        - moments: List of moment dictionaries (id, title, thumb_url, page_url, views).
        - recommended_videos: List of recommended video dictionaries (id, title, duration, thumb_url, page_url, views).
        - trending_videos: List of trending video dictionaries (id, title, duration, thumb_url, page_url, views).
        - pagination: Pagination details (current_page, last_page, page_link_template, page_link_first).
        """
        try:
            # Validate pornstar_name
            if not pornstar_name:
                raise ValueError("Pornstar name is required")

            # Construct URL
            url = f"{self.BASE_URL}/pornstars/{pornstar_name.replace(' ', '-')}"
            if page > 1:
                url += f"?page={page}"

            # Fetch page
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract initials-script JSON
            initials_data = None
            initials_script = soup.find('script', id='initials-script')
            if initials_script and initials_script.string:
                try:
                    json_match = re.search(r'window\.initials\s*=\s*({.*?});', initials_script.string, re.DOTALL)
                    if json_match:
                        initials_data = json.loads(json_match.group(1))
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")

            if not initials_data:
                print("No initials data found")
                return {
                    'pornstar_info': {},
                    'moments': [],
                    'recommended_videos': [],
                    'trending_videos': [],
                    'pagination': {}
                }

            # Extract pornstar information with safe checks
            info_component = initials_data.get('infoComponent', {})
            pornstar_top = info_component.get('pornstarTop', {}) if info_component else {}
            subscribe_buttons = info_component.get('subscribeButtonsProps', {}) if info_component else {}
            
            pornstar_info = {
                'name': pornstar_top.get('name', 'N/A'),
                'country': pornstar_top.get('country', 'N/A'),
                'translated_country_name': pornstar_top.get('translatedCountryName', 'N/A'),
                'views': pornstar_top.get('viewsCount', 0),
                'video_count': pornstar_top.get('videoCount', 0),
                'avatar': pornstar_top.get('thumbUrl', 'N/A'),
                'subscribers': subscribe_buttons.get('subscribeButtonProps', {}).get('subscribers', 0) if subscribe_buttons else 0,
                'rating': pornstar_top.get('rating', 'N/A'),
                'related_pornstars_url': pornstar_top.get('relatedPornstarsListUrl', 'N/A'),
                'fan_club_link': subscribe_buttons.get('fanClubButtonProps', {}).get('link', 'N/A') if subscribe_buttons else 'N/A'
            }

            # Extract moments
            moments_list = initials_data.get('momentsListComponent', {}).get('videoThumbProps', [])
            moments = []
            for moment in moments_list:
                moments.append({
                    'id': moment.get('id', None),
                    'title': moment.get('title', 'N/A'),
                    'thumb_url': moment.get('thumbURL', 'N/A'),
                    'image_url': moment.get('imageURL', 'N/A'),
                    'page_url': moment.get('pageURL', 'N/A'),
                    'views': moment.get('views', 0),
                    'trailer_url': moment.get('trailerURL', 'N/A'),
                    'moment_as_video': moment.get('momentAsVideo', False)
                })

            # Extract trending videos
            trending_videos = []
            trending_list = initials_data.get('trendingVideoSectionComponent', {}).get('videoListProps', {}).get('videoThumbProps', [])
            for video in trending_list:
                trending_videos.append({
                    'id': video.get('id', None),
                    'title': video.get('title', 'N/A'),
                    'duration': video.get('duration', 0),
                    'thumb_url': video.get('thumbURL', 'N/A'),
                    'image_url': video.get('imageURL', 'N/A'),
                    'page_url': video.get('pageURL', 'N/A'),
                    'views': video.get('views', 0),
                    'trailer_url': video.get('trailerURL', 'N/A'),
                    'has_producer_badge': video.get('hasProducerBadge', False)
                })

            # Extract pagination
            pagination_component = initials_data.get('paginationComponent', {})
            pagination = {
                'current_page': pagination_component.get('currentPageNumber', 1),
                'last_page': pagination_component.get('lastPageNumber', 1),
                'page_link_template': pagination_component.get('pageLinkTemplate', ''),
                'page_link_first': pagination_component.get('pageLinkFirst', '')
            }

            return {
                'pornstar_info': pornstar_info,
                'moments': moments,
                'trending_videos': trending_videos,
                'pagination': pagination
            }

        except requests.RequestException as e:
            return {
                'pornstar_info': {},
                'moments': [],
                'trending_videos': [],
                'pagination': {}
            }
        except Exception as e:
            return {"error": f"Error extracting information: {str(e)}"}

    def scrape_photo_categories(self, letter: str = '') -> Dict[str, Union[List[Dict], Dict]]:
        """
        Scrape photo categories from xHamster's photo categories page, optionally filtered by letter.

        Parameters:
        - letter: Optional letter to filter categories (e.g., 'A', 'B', '#'). If empty, fetches main categories page.

        URL Construction Rules:
        - Base: https://xhamster.com/photos/categories
        - Letter filter: /photos/categories-<letter> (e.g., /photos/categories-a for 'A', /photos/categories-0 for '#')
        - If letter is empty, uses base URL.

        Returns:
        - A dictionary containing:
          - categories: List of category dictionaries (id, name, url, hint, flag, is_active, is_language_group, is_tag)
          - letter_links: Dictionary of letter-based navigation links (e.g., {'A': 'url', 'B': 'url', ...})
          - page_info: Page metadata (content_type, page_title, orientation, current_lang)
        """
        try:
            # Construct URL
            url = f"{self.BASE_URL}/photos/categories"
            if letter:
                url = f"{self.BASE_URL}/photos/categories-{letter.lower() if letter != '#' else '0'}"

            # Fetch page
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract initials-script JSON
            initials_data = None
            initials_script = soup.find('script', id='initials-script')
            if initials_script and initials_script.string:
                try:
                    json_match = re.search(r'window\.initials\s*=\s*({.*?});', initials_script.string, re.DOTALL)
                    if json_match:
                        initials_data = json.loads(json_match.group(1))
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")

            if not initials_data:
                return {
                    'categories': [],
                    'letter_links': {},
                    'page_info': {}
                }

            # Extract categories and letter links
            page_store = initials_data.get('pageStore', {})
            body = page_store.get('body', {})
            category_list = body.get('list', {})

            categories = []
            if letter:
                # If a specific letter is provided, only include categories for that letter
                letter_key = letter if letter != '#' else '#'
                for cat in category_list.get(letter_key, []):
                    categories.append({
                        'id': cat.get('id', None),
                        'name': cat.get('name', 'N/A'),
                        'url': cat.get('url', 'N/A'),
                        'hint': cat.get('hint', None),
                        'flag': cat.get('flag', None)
                    })
            else:
                # If no letter is provided, include all categories
                for letter_key, cat_list in category_list.items():
                    for cat in cat_list:
                        categories.append({
                            'id': cat.get('id', None),
                            'name': cat.get('name', 'N/A'),
                            'url': cat.get('url', 'N/A'),
                            'hint': cat.get('hint', None),
                            'flag': cat.get('flag', None)
                        })

            # Extract letter links
            letter_links = body.get('letterLinks', {})

            # Extract page info
            page_info = {
                'content_type': page_store.get('contentType', 'N/A'),
                'page_title': page_store.get('pageTitle', 'N/A'),
                'orientation': page_store.get('orientation', 'N/A'),
                'current_lang': body.get('currentLang', 'N/A')
            }

            return {
                'categories': categories,
                'letter_links': letter_links,
                'page_info': page_info
            }

        except requests.RequestException as e:
            print(f"Request error: {e}")
            return {
                'categories': [],
                'letter_links': {},
                'page_info': {}
            }
        except Exception as e:
            print(f"Unexpected error: {e}")
            return {
                'categories': [],
                'letter_links': {},
                'page_info': {}
            }

    def scrape_category_results(self, category: str, page: int = 1, orientation: str = 'straight') -> Dict[str, Union[List[Dict], Dict]]:
        """
        Scrape photo gallery results for a specific category from xHamster.

        Parameters:
        - category: Category name (e.g., 'algerian'). Required.
        - page: Page number for pagination (default: 1). Appended as /{page} if >1.
        - orientation: Orientation filter ('straight', 'gay', 'shemale'). Default: 'straight'.

        URL Construction Rules:
        - Base: https://xhamster.com/photos/categories/<category>
        - Pagination: /<page> if page > 1
        - Orientation: Included in JSON data extraction, not URL

        Returns:
        - A dictionary containing:
          - galleries: List of gallery dictionaries (id, link, title, imgSrc, photosCount, viewsText, isGeoBlocked, author, isBlurred, accessText, isPublic)
          - related_videos: List of related video dictionaries (id, duration, created, title, thumbURL, pageURL, views)
          - pagination: Pagination details (currentPageNumber, lastPageNumber, pageLinkTemplate, pageLinkFirst)
          - page_info: Page metadata (title, flagName, isDesktop, pageType)
        """
        try:
            # Validate category
            if not category:
                raise ValueError("Category is required")

            # Construct URL
            url = f"{self.BASE_URL}/photos/categories/{category.replace(' ', '-')}"
            if page > 1:
                url += f"/{page}"

            # Fetch page
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract initials-script JSON
            initials_data = None
            initials_script = soup.find('script', id='initials-script')
            if initials_script and initials_script.string:
                try:
                    json_match = re.search(r'window\.initials\s*=\s*({.*?});', initials_script.string, re.DOTALL)
                    if json_match:
                        initials_data = json.loads(json_match.group(1))
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")

            if not initials_data:
                return {
                    'galleries': [],
                    'related_videos': [],
                    'pagination': {},
                    'page_info': {}
                }

            # Extract photosPage data
            photos_page = initials_data.get('photosPage', {})

            # Extract galleries
            galleries = []
            galleries_items = photos_page.get('galleriesItems', [])
            for item in galleries_items:
                galleries.append({
                    'id': item.get('id', None),
                    'link': item.get('link', 'N/A'),
                    'title': item.get('title', 'N/A'),
                    'imgSrc': item.get('imgSrc', 'N/A'),
                    'imgSrcset': item.get('imgSrcset', 'N/A'),
                    'photosCount': item.get('photosCount', 0),
                    'views': parse_views(item.get('viewsText', 'N/A').replace('views', '').replace(' ', '')),
                    'isGeoBlocked': item.get('isGeoBlocked', False),
                    'author': item.get('author', None),
                    'isBlurred': item.get('isBlurred', False),
                    'accessText': item.get('accessText', None),
                    'isPublic': item.get('isPublic', True)
                })

            # Extract related videos
            related_videos = []
            video_thumb_props = photos_page.get('crossListingProps', {}).get('videos', {}).get('videoThumbProps', [])
            for video in video_thumb_props:
                related_videos.append({
                    'id': video.get('id', None),
                    'duration': video.get('duration', 0),
                    'created': video.get('created', 0),
                    'title': video.get('title', 'N/A'),
                    'thumbURL': video.get('thumbURL', 'N/A'),
                    'pageURL': video.get('pageURL', 'N/A'),
                    'views': video.get('views', 0)
                })

            # Extract pagination
            pagination_props = photos_page.get('paginationProps', {})
            pagination = {
                'currentPageNumber': pagination_props.get('currentPageNumber', 1),
                'lastPageNumber': pagination_props.get('lastPageNumber', 1),
                'pageLinkTemplate': pagination_props.get('pageLinkTemplate', ''),
                'pageLinkFirst': pagination_props.get('pageLinkFirst', '')
            }

            # Extract page info
            page_info = {
                'title': photos_page.get('titleProps', {}).get('title', 'N/A'),
                'flagName': photos_page.get('titleProps', {}).get('flagName', 'N/A'),
                'isDesktop': photos_page.get('isDesktop', False),
                'pageType': photos_page.get('pageType', 'N/A')
            }

            return {
                'galleries': galleries,
                'related_videos': related_videos,
                'pagination': pagination,
                'page_info': page_info
            }

        except requests.RequestException as e:
            print(f"Request error: {e}")
            return {
                'galleries': [],
                'related_videos': [],
                'pagination': {},
                'page_info': {}
            }
        except Exception as e:
            print(f"Unexpected error: {e}")
            return {
                'galleries': [],
                'related_videos': [],
                'pagination': {},
                'page_info': {}
            }

    def scrape_gallery_information(self, gallery_url: str = '') -> Dict[str, Union[str, dict, list]]:
        """
        Scrape detailed information about a specific xHamster gallery from the provided URL.

        Parameters:
        - gallery_url: A valid xHamster gallery URL (e.g., https://xhamster.com/photos/gallery/blonde-big-tits-mom-16369503).

        Returns:
        - A dictionary containing gallery metadata including title, views, rating, tags, author details, likes, dislikes, photos, related galleries, and related videos.

        Raises:
        - ValueError: If the gallery URL is invalid or scraping fails.
        - requests.RequestException: If the HTTP request fails.
        """
        try:
            # Validate URL
            if not gallery_url or 'xhamster.com/photos/gallery' not in gallery_url:
                raise ValueError("Invalid xHamster gallery URL")

            response = requests.get(gallery_url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            gallery_info = {}

            # Extract window.initials JSON data
            initials_data = None
            initials_script = soup.find('script', id='initials-script')
            if initials_script and initials_script.string:
                try:
                    json_match = re.search(r'window\.initials\s*=\s*({.*?});', initials_script.string, re.DOTALL)
                    if json_match:
                        initials_data = json.loads(json_match.group(1))
                    else:
                        raise ValueError("No JSON data found in initials-script")
                except json.JSONDecodeError as e:
                    raise ValueError(f"JSON decode error in initials-script: {e}")

            if not initials_data:
                raise ValueError("No initials data found")

            # Extract gallery data
            gallery_model = initials_data.get('galleryPage', {}).get('galleryModel', {})
            gallery_info['title'] = gallery_model.get('title', 'N/A')
            gallery_info['views'] = str(gallery_model.get('views', 'N/A'))
            gallery_info['rating'] = str(gallery_model.get('rating', {}).get('value', 'N/A')) + '%'

            # Extract tags
            gallery_info['tags'] = [cat.get('name', '') for cat in gallery_model.get('categories', []) if cat.get('name')]

            # Extract author information
            author_info = initials_data.get('galleryPage', {}).get('infoProps', {}).get('authorInfoProps', {})
            gallery_info['author'] = {
                'name': author_info.get('authorName', 'N/A'),
                'avatar': 'N/A',  # Avatar not available in provided JSON
                'subscribers': str(initials_data.get('galleryPage', {}).get('infoProps', {}).get('subscribeButtonProps', {}).get('subscribers', 'N/A')),
                'url': author_info.get('authorLink', 'N/A')
            }

            # Extract likes and dislikes
            rating = gallery_model.get('rating', {})
            gallery_info['likes'] = str(rating.get('likes', 'N/A'))
            gallery_info['dislikes'] = str(rating.get('dislikes', 'N/A'))

            # Extract gallery URL
            gallery_info['gallery_url'] = gallery_model.get('pageURL', gallery_url)

            # Extract photos
            photos = []
            photo_items = initials_data.get('galleryPage', {}).get('photoItems', [])
            for idx, photo in enumerate(gallery_model.get('photos', [])):
                # Ensure photoItems has a corresponding entry; fallback to empty dict if not
                photo_item = photo_items[idx] if idx < len(photo_items) else {}
                photos.append({
                    'id': photo.get('id', None),
                    'page_url': photo.get('pageURL', 'N/A'),
                    'thumb_url': photo.get('thumbURL', 'N/A'),
                    'image_url': photo.get('imageURL', 'N/A'),
                    'height': photo.get('height', 0),
                    'width': photo.get('width', 0),
                    'alt': photo_item.get('alt', 'N/A')
                })
            gallery_info['photos'] = photos

            # Extract related galleries
            related_galleries = []
            related_collection = initials_data.get('relatedData', {}).get('relatedGalleriesCollection', [])
            for gallery in related_collection:
                related_galleries.append({
                    'id': gallery.get('id', None),
                    'title': gallery.get('title', 'N/A'),
                    'page_url': gallery.get('pageURL', 'N/A'),
                    'thumb_url': gallery.get('thumbURL', 'N/A'),
                    'views': str(gallery.get('views', 'N/A'))
                })
            gallery_info['related_galleries'] = related_galleries

            # Extract related videos
            related_videos = []
            related_videos_collection = initials_data.get('relatedData', {}).get('relatedVideosCollection', [])
            for video in related_videos_collection:
                related_videos.append({
                    'id': video.get('id', None),
                    'title': video.get('title', 'N/A'),
                    'page_url': video.get('pageURL', 'N/A'),
                    'thumb_url': video.get('thumbURL', 'N/A'),
                    'views': str(video.get('views', 'N/A')),
                    'duration': video.get('duration', 0),  # Duration in seconds
                    'rating': str(video.get('rating', {}).get('value', 'N/A')) + '%',
                    'is_hd': video.get('isHD', False),
                    'is_vr': video.get('isVR', False)
                })
            gallery_info['related_videos'] = related_videos

            return gallery_info

        except requests.RequestException as e:
            raise ValueError(f"Request error: {e}")
        except Exception as e:
            raise ValueError(f"Unexpected error: {e}")