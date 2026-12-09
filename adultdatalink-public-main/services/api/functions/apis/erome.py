import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
from urllib.parse import urlencode
import re


class EromeApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.erome.com"
        self.session = requests.Session()
        self.session.headers.update(headers or {})
        self.proxies = proxies
        # self._accept_disclaimer()

    def _accept_disclaimer(self):
        landing = self.session.get(self.BASE_URL, proxies=self.proxies, timeout=10)

        # If Erome returns disclaimer page, simulate clicking "I am 18+"
        if 'disclaimer' in self.session.cookies.get_dict():
            return

        self.session.cookies.set(
            "disclaimer",
            "true",  # or parsed token, site accepts boolean override
            domain=".erome.com",
            path="/"
        )

    def _parse_number(self, text: str) -> int:
        """
        Parse a formatted number string (e.g., '1,3K', '13,5M', '1234') into an integer.
        
        Args:
            text (str): The text to parse (e.g., '13,5M', '1234').
            
        Returns:
            int: The parsed integer value, or 0 if parsing fails.
        """
        try:
            # Remove whitespace and normalize text
            text = text.replace('\n', '').strip()
            
            # Handle 'M' suffix (e.g., '13,5M' -> 13500000)
            if text.endswith('M'):
                num_str = text[:-1].replace(',', '.')
                return int(float(num_str) * 1_000_000)
            
            # Handle 'K' suffix (e.g., '1,3K' -> 1300)
            if text.endswith('K'):
                num_str = text[:-1].replace(',', '.')
                return int(float(num_str) * 1_000)
            
            # Handle regular numbers with commas (e.g., '1,234')
            text = text.replace(',', '')
            return int(text)
        except (ValueError, TypeError):
            return 0

    def scrape_user(self, username: str, max_pages: int = 1) -> Union[Dict, Dict]:
        """
        Scrape user profile information and posts from an Erome user page, with pagination support.

        Args:
            username (str): The username or full URL (e.g., 'baddie_leaker' or 'https://www.erome.com/baddie_leaker').
            max_pages (int): Maximum number of pages to scrape for posts. Defaults to 1.

        Returns:
            Union[Dict, Dict]: A dictionary containing user metadata and posts, or an error dictionary.
        """
        if "https://" in username:
            user_url = username
            username = user_url.split('/')[-1].split('?')[0]
        else:
            user_url = f"{self.BASE_URL}/{username}"

        user_data = {
            'username': username,
            'avatar': None,
            'post_count': 0,
            'view_count': 0,
            'follower_count': 0,
            'bio': None,
            'posts': []
        }

        # Scrape user profile page (first page)
        try:
            response = self.session.get(user_url,  proxies=self.proxies, timeout=10)
        except requests.RequestException as e:
            return {'api_error': str(e), 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')

        # Extract avatar
        avatar = soup.find('img', class_='avatar')
        user_data['avatar'] = avatar['src'] if avatar else None

        # Extract user info (post count, view count, follower count)
        user_info = soup.find('div', class_='user-info')
        if user_info:
            spans = user_info.find_all('span', recursive=False)  # Only top-level spans
            for span in spans:
                # Get text excluding nested spans (e.g., '523' instead of '523 ALBUMS')
                nested_span = span.find('span')
                if nested_span:
                    # Extract text before the nested span
                    text = ''.join(span.find_all(text=True, recursive=False)).strip()
                    # Check the nested span's text to determine the metric
                    nested_text = nested_span.text.strip()
                    if nested_text == 'ALBUMS':
                        user_data['post_count'] = self._parse_number(text)
                    elif nested_text == 'VIEWS':
                        user_data['view_count'] = self._parse_number(text)
                    elif nested_text == 'FOLLOWERS':
                        user_data['follower_count'] = self._parse_number(text)
                else:
                    # Fallback: use full span text if no nested span
                    text = span.text.strip()
                    if 'ALBUMS' in text:
                        user_data['post_count'] = self._parse_number(text.split()[0])
                    elif 'VIEWS' in text:
                        user_data['view_count'] = self._parse_number(text.split()[0])
                    elif 'FOLLOWERS' in text:
                        user_data['follower_count'] = self._parse_number(text.split()[0])

        # Extract bio
        bio = soup.find('p', class_='bio')
        user_data['bio'] = bio.text.strip() if bio else None

        # Scrape posts from the first page
        user_data['posts'].extend(self._scrape_user_posts(soup))

        # Handle pagination for additional pages
        current_page = 1
        while current_page < max_pages:
            current_page += 1
            page_url = f"{self.BASE_URL}/{username}?page={current_page}"
            try:
                response = self.session.get(page_url,  proxies=self.proxies, timeout=10)
            except requests.RequestException as e:
                break

            soup = BeautifulSoup(response.text, 'html.parser')
            posts = self._scrape_user_posts(soup)
            if not posts:  # No more posts to scrape
                break
            user_data['posts'].extend(posts)

        return user_data

    def _scrape_user_posts(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Helper method to scrape posts from a user profile page.

        Args:
            soup (BeautifulSoup): Parsed HTML of the page.

        Returns:
            List[Dict]: List of post metadata dictionaries.
        """
        posts = []
        albums = soup.find_all('div', class_='album')
        for album in albums:
            post_data = {}

            # Extract album link
            album_link = album.find('a', class_='album-link')
            post_data['album_link'] = album_link['href'] if album_link else None

            # Extract title
            album_title = album.find('a', class_='album-title')
            post_data['title'] = album_title.text.strip() if album_title else None

            # Extract thumbnail
            thumbnail = album.find('img', class_='album-thumbnail')
            post_data['thumbnail'] = thumbnail.get('data-src') or thumbnail.get('src') if thumbnail else None

            # Extract views
            views = album.find('span', class_='album-bottom-views')
            post_data['views'] = self._parse_number(views.text) if views else 0

            # Extract video count
            video_amount = album.find('span', class_='album-videos')
            post_data['video_count'] = self._parse_number(video_amount.text) if video_amount else 0

            # Extract image count
            image_amount = album.find('span', class_='album-images')
            post_data['image_count'] = self._parse_number(image_amount.text) if image_amount else 0

            posts.append(post_data)

        return posts

    def scrape_home(self, feed_type: str = 'hot', page_number: int = 0) -> Union[List[Dict], Dict]:
        """
        Scrape album metadata from the Erome homepage.
        
        Args:
            feed_type (str): The type of feed to scrape ('hot', 'new', etc.). Defaults to 'hot'.
            page_number (int): The page number to scrape (0 for the first page). Defaults to 0.
            
        Returns:
            Union[List[Dict], Dict]: A list of album metadata dictionaries, or an error dictionary.
        """
        if feed_type == 'hot':
            initial_page_url = f"{self.BASE_URL}/explore?page={page_number}" if page_number > 0 else f"{self.BASE_URL}/explore" 
        else:
            initial_page_url = f"{self.BASE_URL}/explore/{feed_type}?page={page_number}" if page_number > 0 else f"{self.BASE_URL}/explore/{feed_type}" 

        try:
            response = self.session.get(initial_page_url,  proxies=self.proxies, timeout=10)
        except requests.RequestException as e:
            return {'api_error': str(e), 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')

        albums = soup.find_all('div', class_='album')
        results = []

        for album in albums:
            album_data = {}
            
            album_link = album.find('a', class_='album-link')
            album_data['album_link'] = album_link['href'] if album_link else None
            
            # Extract title
            album_title = album.find('a', class_='album-title')
            album_data['title'] = album_title.text.strip() if album_title else None
            
            # Extract thumbnail
            thumbnail = album.find('img', class_='album-thumbnail')
            album_data['thumbnail'] = (thumbnail.get('data-src') or thumbnail.get('src')) if thumbnail else None
            
            # Extract user
            user = album.find('span', class_='album-user')
            album_data['user'] = user.text.strip() if user else None
            
            # Extract user avatar image URL
            avatar = album.find('img', class_='avatar')
            album_data['user_avatar'] = (avatar.get('src') or avatar.get('data-src')) if avatar else None
            
            # Extract views
            views = album.find('span', class_='album-bottom-views')
            album_data['views'] = self._parse_number(views.text) if views else 0
            
            # Extract video amount
            video_amount = album.find('span', class_='album-videos')
            album_data['video_amount'] = self._parse_number(video_amount.text) if video_amount else 0

            
            results.append(album_data)

        return results

    def scrape_album(self, album_id: str) -> Union[Dict, Dict]:
        """
        Scrape detailed metadata from an Erome album page, including videos and images.

        Args:
            album_id (str): The album ID (e.g., '1Yym14jI' or the url).

        Returns:
            Union[Dict, Dict]: A dictionary containing album metadata, or an error dictionary.
        """
        if "https://" in album_id:
            album_url = album_id
        else:
            album_url = f"{self.BASE_URL}/a/{album_id}"
        try:
            response = self.session.get(album_url,  proxies=self.proxies, timeout=10)
        except requests.RequestException as e:
            return {'api_error': str(e), 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')
        album_data = {}

        # Extract title
        title = soup.find('h1')
        album_data['title'] = title.text.strip() if title else None

        # Extract user
        user = soup.find('a', id='user_name')
        album_data['user'] = user.text.strip() if user else None

        # Extract user profile picture
        user_avatar = soup.find('img', class_='avatar')
        album_data['user_avatar'] = user_avatar['src'] if user_avatar else None

        # Extract views
        views = soup.find('span', class_='mr-5')
        album_data['views'] = self._parse_number(views.text) if views else 0

        # Extract likes
        likes_btn = soup.find('button', class_='btn btn-grey')
        likes = likes_btn.find('b') if likes_btn else None
        album_data['likes'] = self._parse_number(likes.text) if likes else 0

        # Extract reposts
        reposts = soup.find('span', id='repost_count')
        album_data['reposts'] = self._parse_number(reposts.text) if reposts else 0

        # Extract comments
        comments = []
        comment_divs = soup.find_all('div', class_='comment')
        for comment in comment_divs:
            username = comment.find('a')
            comment_text = comment.find('span', class_='comment-text')
            comments.append({
                'username': username.text.strip() if username else None,
                'text': comment_text.text.strip() if comment_text else None
            })
        album_data['comments'] = comments

        # Extract video sources
        video_sources = []
        seen = set()
        for video in soup.find_all('video'):
            source = video.find('source')
            if source and (src := source.get('src')) and src not in seen:
                seen.add(src)
                video_sources.append(src)
        album_data['video_sources'] = video_sources

        # Extract image sources
        image_sources = []
        seen_imgs = set()
        for img_div in soup.find_all('div', class_='img'):
            src = img_div.get('data-src')
            if not src:
                img_tag = img_div.find('img')
                if img_tag:
                    src = img_tag.get('data-src') or img_tag.get('src')
            if src and src not in seen_imgs:
                seen_imgs.add(src)
                image_sources.append(src)
        album_data['image_sources'] = image_sources

        # Extract tags
        tags = []
        tag_elements = soup.find('p', class_='mt-10')
        if tag_elements:
            for tag in tag_elements.find_all('a'):
                tag_text = tag.text.strip()
                if tag_text.startswith('#'):
                    tag_text = tag_text[1:]  # Remove '#' prefix
                tags.append(tag_text)
        album_data['tags'] = tags

        # Extract more posts
        more_posts = []
        albums = soup.find_all('div', class_='col-lg-2 col-md-2 col-sm-3 col-xs-4  col-xxs-6 col-tn-6 album')
        for album in albums:
            album_link = album.find('a', class_='album-link')
            album_title = album.find('a', class_='album-title')
            album_user = album.find('span', class_='album-user')
            album_thumbnail = album.find('img', class_='album-thumbnail')
            album_videos = album.find('span', class_='album-videos')
            album_images = album.find('span', class_='album-images')

            more_posts.append({
                'album_link': album_link['href'] if album_link else None,
                'title': album_title.text.strip() if album_title else None,
                'username': re.sub(r'\s+', ' ', album_user.text.strip()) if album_user else None,
                'thumbnail': album_thumbnail.get('data-src') or album_thumbnail.get('src') if album_thumbnail else None,
                'video_count': self._parse_number(album_videos.text) if album_videos else 0,
                'image_count': self._parse_number(album_images.text) if album_images else 0
            })
        album_data['more_posts'] = more_posts

        return album_data

    def scrape_search(self, query: str, order: str = 'hot', page_number: int = 0) -> Union[List[Dict], Dict]:
        """
        Scrape album metadata from an Erome search results page.

        Args:
            query (str): The search query (e.g., 'boobs').
            order (str): The order of results ('hot' or 'new'). Defaults to 'hot'.
            page_number (int): The page number to scrape (0 for the first page). Defaults to 0.

        Returns:
            Union[List[Dict], Dict]: A list of album metadata dictionaries, or an error dictionary.
        """
        # Construct the search URL
        base_url = f"{self.BASE_URL}/search"
        params = {'q': query}
        if order == 'new':
            params['o'] = 'new'
        if page_number > 0:
            params['page'] = page_number
        search_url = f"{base_url}?{urlencode(params)}"

        try:
            response = self.session.get(search_url,  proxies=self.proxies, timeout=10)
        except requests.RequestException as e:
            return {'api_error': str(e), 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')
        albums = soup.find_all('div', class_='album')
        results = []

        for album in albums:
            album_data = {}

            # Extract album link
            album_link = album.find('a', class_='album-link')
            album_data['album_link'] = album_link['href'] if album_link else None

            # Extract title
            album_title = album.find('a', class_='album-title')
            album_data['title'] = album_title.text.strip() if album_title else None

            # Extract thumbnail
            thumbnail = album.find('img', class_='album-thumbnail')
            album_data['thumbnail'] = thumbnail.get('data-src') or thumbnail.get('src') if thumbnail else None

            # Extract user
            user = album.find('span', class_='album-user')
            album_data['user'] = re.sub(r'\s+', ' ', user.text.strip()) if user else None

            # Extract user avatar
            avatar = album.find('img', class_='avatar')
            album_data['user_avatar'] = avatar['src'] if avatar and avatar.get('src') != '' else None
            if not album_data['user_avatar']:
                default_avatar = album.find('div', class_='default-avatar')
                album_data['user_avatar'] = default_avatar.text.strip() if default_avatar else None

            # Extract views
            views = album.find('span', class_='album-bottom-views')
            album_data['views'] = self._parse_number(views.text) if views else 0

            # Extract video count
            video_amount = album.find('span', class_='album-videos')
            album_data['video_amount'] = self._parse_number(video_amount.text) if video_amount else 0

            # Extract image count
            image_amount = album.find('span', class_='album-images')
            album_data['image_amount'] = self._parse_number(image_amount.text) if image_amount else 0

            results.append(album_data)

        return results


