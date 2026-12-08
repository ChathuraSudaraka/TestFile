import re
import requests

from bs4 import BeautifulSoup
from typing import Union, Dict, List
from urllib.parse import urlencode
import re

class EpornerApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.API_BASE_URL = "https://www.eporner.com/api/v2"
        self.API_HEADERS = {"Content-Type" : "application/json"}

        self.SITE_BASE_URL = "https://www.eporner.com"
        self.SITE_HEADERS = headers

        self.proxies = proxies
        
    def search(self, query: Union[str, None] = None, per_page: Union[int, None] = None, page: Union[int, None] = None, thumbsize: Union[str, None] = None, order: Union[str, None] = None, gay: Union[int, None] = None, lq: Union[int, None] = None, search_format: Union[str, None] = None):
        full_url = f"{self.API_BASE_URL}/video/search/?query={query}&per_page={per_page}&page={page}&thumbsize={thumbsize}&order={order}&gay={gay}&lq={lq}&format={search_format}"
        response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
        if response.status_code == 200:
            return response.json()
        else:
            return {'api_error': response, 'code': response.status_code}

    def search_video_by_id(self, video_id: Union[str, None] = None, thumbsize: Union[str, None] = None, search_format: Union[str, None] = None):
        full_url = f"{self.API_BASE_URL}/video/id/?id={video_id}&thumbsize={thumbsize}&format={search_format}"
        response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
        if response.status_code == 200:
            return response.json()
        else:
            return {'api_error': response, 'code': response.status_code}

    def get_model_information(self, model_name: Union[str, None] = None):
        model_name = model_name.lower().strip().replace(' ', '-')
        initial_page_url = f'{self.SITE_BASE_URL}/search/{model_name}/'

        # First request to get the search page
        response = requests.get(initial_page_url, headers=self.SITE_HEADERS, proxies=self.proxies)
        if response.status_code != 200:
            return {'api_error': response, 'code': response.status_code}

        soup = BeautifulSoup(response.text, 'html.parser')
        profile_link = soup.find('a', href=lambda href: href and href.startswith("/pornstar") and model_name in href.lower())
        
        if not profile_link or 'href' not in profile_link.attrs:
            return {'message': 'No profile URL found', 'code': 404}

        profile_url = f"{self.SITE_BASE_URL}{profile_link['href']}"
        
        profile_response = requests.get(profile_url, headers=self.SITE_HEADERS, proxies=self.proxies)
        
        if profile_response.status_code == 200:
            profile_soup = BeautifulSoup(profile_response.text, 'html.parser')
            
            bio_div = profile_soup.find('div', id='pornstarbio')
            if not bio_div:
                return {'message': 'Profile bio not found', 'code': 404}

            bio_info = {
                'name': bio_div.find('h1').text.strip() if bio_div.find('h1') else '',
                'subscribers': bio_div.find('div', id='resppssubcnt').find('span').text.strip() if bio_div.find('div', id='resppssubcnt') else '',
                'image_url': bio_div.find('img')['src'] if bio_div.find('img') else '',
                'videos_count': bio_div.find('div', class_='ps1a').find('a').find('span').text.strip() if bio_div.find('div', class_='ps1a') else '',
                'photos_count': bio_div.find('div', class_='ps1a').find_all('a')[1].find('span').text.strip() if bio_div.find('div', class_='ps1a') and len(bio_div.find('div', class_='ps1a').find_all('a')) > 1 else ''
            }

            stats_div = bio_div.find('div', class_='psbio ps3')
            if stats_div:
                stats = {}
                for div in stats_div.find_all('div'):
                    text = div.text.split(':')
                    if len(text) == 2:
                        key = text[0].strip().lower().replace(' ', '_')
                        value = div.find('span').text.strip() if div.find('span') else ''
                        stats[key] = value
                bio_info['stats'] = stats

            attributes_div = bio_div.find('div', class_='psbio ps2')
            if attributes_div:
                attributes = {}
                for li in attributes_div.find_all('li'):
                    span = li.find('span')
                    if span:
                        key = span.text.strip().lower().replace(':', '').replace(' ', '_')
                        value = li.find('div', class_='cllnumber').text.strip() if li.find('div', class_='cllnumber') else ''
                        attributes[key] = value
                bio_info['attributes'] = attributes

            websites_div = bio_div.find('div', class_='psbio ps5')
            if websites_div:
                websites = {}
                for li in websites_div.find('ul', class_='pswebsites').find_all('li'):
                    a = li.find('a')
                    if a:
                        site_type = li.text.split()[0].lower()
                        websites[site_type] = a['href']
                bio_info['websites'] = websites

            bio_text_div = bio_div.find('div', class_='psbio ps6')
            if bio_text_div:
                bio_info['biography'] = bio_text_div.find('p').text.strip() if bio_text_div.find('p') else ''


            videos_div = profile_soup.find('div', id='vidresults')
            videos_list = []
            
            if videos_div:
                for video_div in videos_div.find_all('div', class_='mb'):
                    video_info = {}
                    
                    # Get title and URL
                    title_elem = video_div.find('p', class_='mbtit')
                    if title_elem and title_elem.find('a'):
                        video_info['title'] = title_elem.find('a').text.strip()
                        video_info['url'] = f"{self.SITE_BASE_URL}{title_elem.find('a')['href']}"
                        video_info['id'] = title_elem.find('a')['href'].split("/")[1].split('-')[-1]

                    # Get thumbnail
                    img_elem = video_div.find('img')
                    video_info['thumbnail'] = img_elem['src'] if img_elem and 'src' in img_elem.attrs else ''
                    
                    # Get stats
                    stats_elem = video_div.find('p', class_='mbstats')
                    if stats_elem:
                        video_info['duration'] = stats_elem.find('span', class_='mbtim').text.strip() if stats_elem.find('span', class_='mbtim') else ''
                        video_info['rating'] = stats_elem.find('span', class_='mbrate').text.strip() if stats_elem.find('span', class_='mbrate') else ''
                        video_info['views'] = stats_elem.find('span', class_='mbvie').text.strip() if stats_elem.find('span', class_='mbvie') else ''
                    
                    # Get quality
                    quality_elem = video_div.find('div', class_='mvhdico')
                    if quality_elem:
                        quality_span = quality_elem.find('span', class_='vrico') or quality_elem.find('span')
                        video_info['quality'] = quality_span.text.strip() if quality_span else ''
                    
                    if video_info:
                        videos_list.append(video_info)

            appeared_div = profile_soup.find('div', class_='vidresultsbottom')
            appeared_list = []
            
            if appeared_div:
                for profile_div in appeared_div.find_all('div', class_='mbprofilenew'):
                    appeared_info = {}
                    
                    # Get name and URL
                    title_elem = profile_div.find('p', class_='mbtit')
                    if title_elem and title_elem.find('a'):
                        appeared_info['name'] = title_elem.find('a').text.strip()
                        appeared_info['url'] = f"{self.SITE_BASE_URL}{title_elem.find('a')['href']}"
                    
                    # Get thumbnail
                    img_elem = profile_div.find('img')
                    appeared_info['thumbnail'] = img_elem.get('src') or img_elem.get('data-src') if img_elem else ''
                    
                    if appeared_info:
                        appeared_list.append(appeared_info)


            hardcore_divs = profile_soup.find_all('div', class_='vidresultsbottom')
            hardcore_list = []
            
            if len(hardcore_divs) >= 2:
                hardcore_table = hardcore_divs[1].find('table')
                if hardcore_table:
                    for row in hardcore_table.find('tbody').find_all('tr'):
                        cols = row.find_all('td')
                        if len(cols) == 5:
                            video_info = {
                                'rank': cols[0].text.strip(),
                                'title': cols[1].find('a').text.strip() if cols[1].find('a') else '',
                                'url': cols[1].find('a')['href'] if cols[1].find('a') else '',
                                'duration': cols[2].text.strip(),
                                'views': cols[3].text.strip(),
                                'rating': cols[4].text.strip()
                            }
                            if video_info['url'] and not video_info['url'].startswith('http'):
                                video_info['url'] = f"{self.SITE_BASE_URL}{video_info['url']}"
                            hardcore_list.append(video_info)


            filmography_divs = profile_soup.find_all('div', class_='vidresultsbottom')
            filmography_list = []
            
            if len(filmography_divs) >= 3:
                filmography_table = filmography_divs[2].find('table')
                if filmography_table:
                    for row in filmography_table.find('tbody').find_all('tr'):
                        cols = row.find_all('td')
                        if len(cols) == 5:
                            film_info = {
                                'rank': cols[0].text.strip(),
                                'title': cols[1].text.strip(),
                                'year': cols[2].text.strip(),
                                'distributor': cols[3].text.strip(),
                                'notes': cols[4].text.strip()
                            }
                            filmography_list.append(film_info)


            return {
                'profile_url': profile_url,
                'bio_info': bio_info,
                'monthly_most_viewed_videos': videos_list,
                'appeared_alongside': appeared_list,
                'hardcore_videos': hardcore_list,
                'filmography': filmography_list
            }
        else:
            return {
                'api_error': profile_response,
                'code': profile_response.status_code,
                'profile_url': profile_url
            }

    def get_video_information(self, video_id: Union[str, None] = None) -> dict:
        """
        Extract comprehensive video information and comments from a video ID or URL.

        This method fetches metadata for a video, including title, thumbnail, duration, frame rate,
        resolution, uploader details, views, likes, dislikes, comment count, description, embed URL,
        raw MP4 URLs, download links, related content, actors, and a list of comments with user details
        and voting information.

        Args:
            video_id (str, optional): Video ID (e.g., 'X6Ht8wRCqtO') or full URL of the video page
                (e.g., 'https://www.eporner.com/video-X6Ht8wRCqtO/...').

        Returns:
            dict: A dictionary containing video metadata and comments, or error details if the request fails.
                Structure includes:
                - title (str): Video title.
                - thumbnail (str): URL to the thumbnail image.
                - duration (str): Video duration (e.g., '80min' or 'MM:SS').
                - frame_rate (str): Frame rate (e.g., '60fps').
                - resolution (str): Resolution (e.g., '720p').
                - uploader (dict): Uploader's name and profile URL.
                - views (str): Number of views.
                - likes (str): Number of likes.
                - dislikes (str): Number of dislikes.
                - comments (str): Number of comments.
                - description (str): Video description.
                - embed_url (str): Embed URL for the video.
                - download_links (dict): Mapping of quality and codec to download URLs and sizes.
                - related_content (list): List of related videos with title, URL, thumbnail, etc.
                - video_id (str): The video ID.
                - url (str): Canonical video URL.
                - actors (list): List of actors with names and profile URLs.
                - comment_list (list): List of comments, each with:
                    - username (str): Commenter's username.
                    - profile_url (str): Commenter's profile URL.
                    - text (str): Comment text.
                    - timestamp (str): Time of comment (e.g., '8 months ago').
                    - upvotes (int): Number of upvotes.
                    - downvotes (int): Number of downvotes (negative votes shown as positive count).
                    - replies (list): List of reply comments with same structure.
                - error details (if applicable):
                    - message (str): Error message.
                    - code (int): HTTP status code or 400/500.

        Raises:
            None explicitly, but returns error dictionaries for invalid inputs or failed requests.
        """
        if video_id:
            if 'http' in video_id or 'www' in video_id:
                # Handle provided URL and follow redirects
                try:
                    response = requests.get(video_id, headers=self.SITE_HEADERS, proxies=self.proxies, allow_redirects=True)
                    if response.status_code == 200:
                        video_url = response.url  # Use the final URL after redirects
                    else:
                        return {'message': 'Failed to resolve provided URL', 'code': response.status_code}
                except requests.RequestException as e:
                    return {'message': f'Error accessing provided URL: {str(e)}', 'code': 500}
            else:
                # Fetch URL from API and handle redirects
                full_url = f"{self.API_BASE_URL}/video/id/?id={video_id}&format=json"
                try:
                    url_response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies, allow_redirects=True)
                    if url_response.status_code == 200:
                        try:
                            video_data = url_response.json()
                            video_url = video_data.get('url')
                            if not video_url:
                                return {'message': 'No URL found in API response', 'code': 404}

                            response = requests.get(video_url, headers=self.SITE_HEADERS, proxies=self.proxies, allow_redirects=True)
                            if response.status_code == 200:
                                video_url = response.url
                            else:
                                return {'message': 'Failed to resolve API-provided URL', 'code': response.status_code}
                        except ValueError:
                            return {'message': 'Invalid API response format', 'code': 500}
                    else:
                        return {'message': 'Failed to fetch video URL from API', 'code': url_response.status_code}
                except requests.RequestException as e:
                    return {'message': f'Error accessing API: {str(e)}', 'code': 500}
        else:
            return {'message': 'No video ID or URL provided', 'code': 400}

        try:
            response = requests.get(video_url, headers=self.SITE_HEADERS, proxies=self.proxies, allow_redirects=True)
            if response.status_code != 200:
                return {'api_error': response.text, 'code': response.status_code}
        except requests.RequestException as e:
            return {'message': f'Failed to fetch video page: {str(e)}', 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')
        video_info = {}

        # Extract Title
        title_tag = soup.find('h1')
        video_info['title'] = title_tag.text.strip() if title_tag else ''

        # Extract Thumbnail
        thumbnail_meta = soup.find('meta', property='og:image')
        video_info['thumbnail'] = thumbnail_meta['content'] if thumbnail_meta else ''

        # Extract Duration
        duration_span = soup.find('span', class_='vid-length')
        video_info['duration'] = duration_span.text.strip() if duration_span else ''
        if not video_info['duration']:
            duration_meta = soup.find('meta', property='og:duration')
            if duration_meta:
                seconds = int(duration_meta['content'])
                video_info['duration'] = f"{seconds // 60}:{seconds % 60:02d}"

        # Extract Frame Rate
        fps_span = soup.find('span', class_='vid-quality', string=re.compile('fps'))
        video_info['frame_rate'] = fps_span.text.strip() if fps_span else '60fps'

        # Extract Resolution
        resolution_span = soup.find('span', class_='vid-quality', string=re.compile('p$'))
        video_info['resolution'] = resolution_span.text.strip() if resolution_span else '720p'

        # Extract Uploader
        uploader_tag = soup.find('a', href=re.compile('/profile/'))
        video_info['uploader'] = {
            'name': uploader_tag.text.strip(),
            'url': f"{self.SITE_BASE_URL}{uploader_tag['href']}"
        } if uploader_tag else {'name': '', 'url': ''}

        # Extract Views
        views_div = soup.find('div', id='cinemaviews1')
        video_info['views'] = views_div.text.strip().replace(',', '') if views_div else '0'

        # Extract Likes and Dislikes
        like_div = soup.find('div', class_='likeup')
        dislike_div = soup.find('div', class_='likedown')
        video_info['likes'] = like_div.find('i').text.strip() if like_div and like_div.find('i') else '0'
        video_info['dislikes'] = dislike_div.find('i').text.strip() if dislike_div and dislike_div.find('i') else '0'

        # Extract Comments Count
        comments_span = soup.find('span', class_='uvmspn1')
        video_info['comments'] = comments_span.find('small').text.strip() if comments_span and comments_span.find('small') else '0'

        # Extract Description
        description_div = soup.find('div', class_='video-description')
        video_info['description'] = description_div.text.strip() if description_div else ''
        if not video_info['description']:
            description_meta = soup.find('meta', property='og:description')
            video_info['description'] = description_meta['content'] if description_meta else ''

        embed_meta = soup.find('meta', attrs={'name': 'twitter:image'})
        if 'http' in video_id or 'www' in video_id:
            embed_id = video_id.split('/')[-3].replace('video-', '')
        else:
            embed_id = video_id

        video_info['embed_url'] = f"{self.SITE_BASE_URL}/embed/{embed_id}/"

        # Extract Download Links
        video_info['download_links'] = {}
        download_div = soup.find('div', id='downloaddiv')
        if download_div:
            for link in download_div.find_all('a', href=True):
                href = link['href']
                quality_match = re.search(r'(\d+p)', href)
                quality = quality_match.group(1) if quality_match else 'unknown'
                codec = 'av1' if 'av1' in href.lower() else 'h264'
                size_match = re.search(r'(\d+\.\d+ MB)', link.text)
                size = size_match.group(1) if size_match else 'unknown'
                full_url = f"{self.SITE_BASE_URL}{href}" if not href.startswith('http') else href
                video_info['download_links'][f"{quality}_{codec}"] = {
                    'url': full_url,
                    'size': size
                }

        # Extract Related Content
        related_div = soup.find('div', id='relateddiv')
        related_videos = []
        if related_div:
            for mb_div in related_div.find_all('div', class_='mb'):
                related_info = {}
                title_p = mb_div.find('p', class_='mbtit')
                if title_p and title_p.find('a'):
                    related_info['title'] = title_p.find('a').text.strip()
                    related_info['url'] = f"{self.SITE_BASE_URL}{title_p.find('a')['href']}"
                img_tag = mb_div.find('img', class_='lazyimg')
                related_info['thumbnail'] = img_tag['data-src'] if img_tag and 'data-src' in img_tag.attrs else ''
                stats_p = mb_div.find('p', class_='mbstats')
                if stats_p:
                    related_info['duration'] = stats_p.find('span', class_='mbtim').text.strip() if stats_p.find('span', class_='mbtim') else ''
                    related_info['rating'] = stats_p.find('span', class_='mbrate').text.strip() if stats_p.find('span', class_='mbrate') else ''
                    related_info['views'] = stats_p.find('span', class_='mbvie').text.strip().replace(',', '') if stats_p.find('span', class_='mbvie') else '0'
                if related_info:
                    related_videos.append(related_info)
        video_info['related_content'] = related_videos

        video_info['actors'] = []
        actors = soup.find_all('a', href=re.compile('/pornstar/'))
        for actor in actors:
            video_info['actors'].append({
                'name': actor.text.strip(),
                'url': f"{self.SITE_BASE_URL}{actor['href']}"
            })

        video_info['comment_list'] = []
        comment_div = soup.find('div', id='commentdiv')
        if comment_div:
            def parse_comment(comment_box: BeautifulSoup, margin: int = 0) -> Dict:
                comment_info = {}
                profile_span = comment_box.find('span', class_='commboxtime')
                if profile_span:
                    username_tag = profile_span.find('a', href=True)
                    comment_info['username'] = username_tag.text.strip() if username_tag else ''
                    comment_info['profile_url'] = f"{self.SITE_BASE_URL}{username_tag['href']}" if username_tag else ''
                text_p = comment_box.find('p', itemprop='commentText')
                comment_info['text'] = text_p.text.strip() if text_p else ''
                time_small = profile_span.find('small') if profile_span else None
                comment_info['timestamp'] = time_small.text.strip() if time_small else ''
                vote_div = comment_box.find('div', class_='commboxvote')
                vote_span = vote_div.find('span') if vote_div else None
                if vote_span:
                    vote_text = vote_span.text.strip()
                    vote_num = int(re.search(r'[-+]?\d+', vote_text).group()) if re.search(r'[-+]?\d+', vote_text) else 0
                    if 'votegreen' in vote_span['class']:
                        comment_info['upvotes'] = vote_num
                        comment_info['downvotes'] = 0
                    else:
                        comment_info['upvotes'] = 0
                        comment_info['downvotes'] = abs(vote_num)
                else:
                    comment_info['upvotes'] = 0
                    comment_info['downvotes'] = 0
                comment_info['replies'] = []
                # Check for replies based on margin-left
                next_comments = comment_box.find_next_siblings('div', class_='commbox')
                for next_comment in next_comments:
                    next_margin = int(next_comment.get('style', '').replace('margin-left:', '').replace('px', '').strip()) if 'margin-left' in next_comment.get('style', '') else 0
                    if next_margin > margin:
                        comment_info['replies'].append(parse_comment(next_comment, next_margin))
                    else:
                        break
                return comment_info

            # Parse main comments
            for comment_box in comment_div.find_all('div', class_='commbox', style=lambda x: x is None or 'margin-left:0px' in x):
                video_info['comment_list'].append(parse_comment(comment_box))

            # Handle "Show more comments" section
            more_comments_div = soup.find('div', id='commentmore')
            if more_comments_div:
                for comment_box in more_comments_div.find_all('div', class_='commbox', style=lambda x: x is None or 'margin-left:0px' in x):
                    video_info['comment_list'].append(parse_comment(comment_box))

        # Additional Metadata
        # Use the raw video_id if not a URL, otherwise extract the ID from the URL
        video_info['video_id'] = video_id.split('/')[-2] if ('http' in video_id or 'www' in video_id) else video_id
        video_info['url'] = video_url

        return video_info

    def get_gifs(self, sort: str = 'recent', page: int = 1) -> dict:
        """
        Extract GIF galleries from the porn-gifs section based on sort and page.

        This method fetches and parses the GIFs list page, extracting important information
        for each gallery entry, including preview GIF, title, size, and pagination details.

        Args:
            sort (str): Sorting criterion ('recent', 'viewed', 'rated').
            page (int): Page number (starting from 1).

        Returns:
            dict: A dictionary containing the extracted data:
                - description (str): Category description.
                - gifs (list): List of gallery dictionaries.
                - current_page (int): Current page.
                - has_next (bool): If there's a next page.
                Or error details if the request fails.

        Raises:
            ValueError: If sort is invalid.
        """
        if sort not in ['recent', 'viewed', 'rated']:
            raise ValueError("Invalid sort value. Must be 'recent', 'viewed', or 'rated'.")

        sort_path = ''
        if sort == 'viewed':
            sort_path = 'most-viewed'
        elif sort == 'rated':
            sort_path = 'top-rated'

        if page == 1:
            url = f"{self.SITE_BASE_URL}/porn-gifs/" + (f"{sort_path}/" if sort_path else '')
        else:
            url = f"{self.SITE_BASE_URL}/porn-gifs/{page}/" + (f"{sort_path}/" if sort_path else '')

        try:
            response = requests.get(url, headers=self.SITE_HEADERS, proxies=self.proxies)
            if response.status_code != 200:
                return {'error': 'Failed to fetch GIFs page', 'code': response.status_code}
        except requests.RequestException as e:
            return {'error': f'Error accessing page: {str(e)}', 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')
        result = {'gifs': []}

        # Extract description
        desc_p = soup.find('p', class_='catheadtext')
        result['description'] = desc_p.text.strip() if desc_p else ''

        # Extract GIF galleries
        container = soup.find('div', id='container', class_='photosgrid')
        if container:
            for mb in container.find_all('div', class_='mbphoto2'):
                gif_info = {}
                gif_info['id'] = mb.get('id', '')

                gallery_ico = mb.find('div', class_='mbphoto2_galleryico')
                gif_info['gallery_size'] = int(gallery_ico.text.strip()) if gallery_ico and gallery_ico.text.strip().isdigit() else None

                a = mb.find('a', id=re.compile('^ah'))
                if a:
                    gif_info['gallery_url'] = f"{self.SITE_BASE_URL}{a['href']}" if a['href'] else ''

                    img = a.find('img')
                    if img:
                        gif_info['gif_url'] = img.get('src', '')
                        gif_info['title_attr'] = img.get('title', '')
                        gif_info['width'] = img.get('width', '')
                        gif_info['height'] = img.get('height', '')

                    title_div = mb.find('div', class_='mbtitphoto2')
                    gif_info['title'] = title_div.text.strip() if title_div else ''

                if gif_info.get('gallery_url') or gif_info.get('gif_url'):
                    result['gifs'].append(gif_info)

        # Extract pagination
        numlist = soup.find('div', class_='numlist2')
        if numlist:
            current_span = numlist.find('span', class_='nmhere')
            result['current_page'] = int(current_span.text.strip()) if current_span else page
            result['has_next'] = bool(numlist.find('a', class_='nmnext'))
        else:
            result['current_page'] = page
            result['has_next'] = False

        return result

    def get_gallery_information(self, gallery_url: str) -> dict:
        """
        Extract all relevant information from a GIF/photo gallery page.

        This method fetches and parses the gallery page, extracting title, rating, views, uploader,
        categories, tags, suggested pornstars and categories, and the list of images with their details.

        Args:
            gallery_url (str): The URL of the gallery page.

        Returns:
            dict: A dictionary containing the extracted gallery metadata and images list,
                  or error details if the request fails.
        """
        try:
            response = requests.get(gallery_url, headers=self.SITE_HEADERS, proxies=self.proxies)
            if response.status_code != 200:
                return {'error': 'Failed to fetch gallery page', 'code': response.status_code}
        except requests.RequestException as e:
            return {'error': f'Error accessing page: {str(e)}', 'code': 500}

        soup = BeautifulSoup(response.text, 'html.parser')
        result = {}

        # Extract title
        h1 = soup.find('h1')
        result['title'] = h1.text.strip() if h1 else ''

        # Extract rating, votes, views, photos_count
        middlerbox = soup.find('div', class_='middlerbox')
        if middlerbox:
            rating_match = re.search(r'(\d+)% \| (\d+) votes', middlerbox.text)
            result['rating_percent'] = int(rating_match.group(1)) if rating_match else 0
            result['votes'] = int(rating_match.group(2)) if rating_match else 0

            vp_match = re.search(r'Views: ([\d,]+) &nbsp; Photos: (\d+)', middlerbox.text)
            result['views'] = vp_match.group(1).replace(',', '') if vp_match else '0'
            result['photos_count'] = vp_match.group(2) if vp_match else '0'

        # Extract uploader and upload_date
        uploader_li = soup.find('li', class_='vit-uploader')
        uploader_a = uploader_li.find('a') if uploader_li else None
        result['uploader'] = {
            'name': uploader_a.text.strip() if uploader_a else '',
            'url': f"{self.SITE_BASE_URL}{uploader_a['href']}" if uploader_a else ''
        }
        video_info_tags = soup.find('div', class_='video-info-tags')
        if video_info_tags:
            upload_date = video_info_tags.contents[-1].strip()
            result['upload_date'] = upload_date if upload_date else ''

        # Extract categories
        result['categories'] = []
        for li in soup.find_all('li', class_='vit-category'):
            a = li.find('a')
            if a:
                result['categories'].append({
                    'name': a.text.strip(),
                    'url': f"{self.SITE_BASE_URL}{a['href']}"
                })

        # Extract tags
        result['tags'] = []
        for li in soup.find_all('li', class_='vit-tag'):
            a = li.find('a')
            if a:
                result['tags'].append({
                    'name': a.text.strip(),
                    'url': f"{self.SITE_BASE_URL}{a['href']}"
                })

        # Extract suggested pornstars
        result['suggested_pornstars'] = []
        pornstar_box = soup.find('div', id='suggest-pornstar-box')
        if pornstar_box:
            for div in pornstar_box.find_all('div', class_='commboxvotebar'):
                ps_info = {}
                ps_info['id'] = div.get('id').replace('prnstar', '') if div.get('id') else ''
                vote_div = div.find('div', class_='commboxvote')
                vote_span = vote_div.find('span') if vote_div else None
                ps_info['vote'] = int(vote_span.text.strip()) if vote_span else 0
                name_span = div.find('span', attrs={'class': None})
                ps_info['name'] = name_span.text.strip() if name_span else ''
                if ps_info['name']:
                    result['suggested_pornstars'].append(ps_info)

        # Extract suggested categories
        result['suggested_categories'] = []
        category_box = soup.find('div', id='suggest-category-box')
        if category_box:
            for div in category_box.find_all('div', class_='commboxvotebar'):
                cat_info = {}
                cat_info['id'] = div.get('id').replace('category', '') if div.get('id') else ''
                vote_div = div.find('div', class_='commboxvote')
                vote_span = vote_div.find('span') if vote_div else None
                cat_info['vote'] = int(vote_span.text.strip()) if vote_span else 0
                name_span = div.find('span', attrs={'class': None})
                cat_info['name'] = name_span.text.strip() if name_span else ''
                if cat_info['name']:
                    result['suggested_categories'].append(cat_info)

        # Extract images
        result['images'] = []
        gallerygrid = soup.find('div', class_='photosgrid gallerygrid')
        if gallerygrid:
            for mb in gallerygrid.find_all('div', class_='mbphoto2'):
                img_info = {}
                img_info['id'] = mb.get('id', '')
                img_info['style'] = mb.get('style', '')
                onclick = mb.get('onclick', '')
                index_match = re.search(r"showSlide\('[^']+', (\d+)\)", onclick)
                img_info['index'] = int(index_match.group(1)) if index_match else None
                a = mb.find('a')
                img_info['photo_url'] = f"{self.SITE_BASE_URL}{a['href']}" if a else ''
                img = mb.find('img')
                if img:
                    img_info['img_url'] = img.get('src', '')
                    img_info['alt'] = img.get('alt', '')
                    img_info['title_attr'] = img.get('title', '')
                    img_info['width'] = img.get('width', '')
                    img_info['height'] = img.get('height', '')
                meta = mb.find('div', class_='sg_gallery_meta')
                if meta:
                    img_info['views'] = meta.find('span', class_='mbvie').text.strip() if meta.find('span', class_='mbvie') else '0'
                    img_info['rating'] = meta.find('span', class_='mbrate').text.strip() if meta.find('span', class_='mbrate') else ''
                if img_info:
                    result['images'].append(img_info)

        # Extract gallery_id from onclick if available
        first_mb = soup.find('div', class_='mbphoto2')
        if first_mb:
            onclick = first_mb.get('onclick', '')
            gid_match = re.search(r"showSlide\('([^']+)', \d+\)", onclick)
            result['gallery_id'] = gid_match.group(1) if gid_match else ''

        result['url'] = gallery_url

        return result