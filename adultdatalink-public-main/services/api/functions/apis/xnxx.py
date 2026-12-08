import re
import requests
from bs4 import BeautifulSoup
from typing import Union, Dict, List


class XnxxApi:
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.xnxx.com"
        self.proxies = proxies
        self.headers = headers

    def scrape_video_information(self, video_url: str = '') -> Dict[str, Union[str, dict, list]]:
        """
        Scrape detailed video information from a given video URL.
        
        Params:
            video_url: The URL of the video page to scrape.
        
        Returns:
            Dictionary containing video metadata including title, thumbnail, URLs, duration, quality, views, ratings, tags, embed URL, comments, and description.
        """
        try:
            response = requests.get(video_url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve video information for URL: {video_url}, Status Code: {response.status_code}'}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            video_info = {}

            # Extract title
            title_elem = soup.find('div', class_='video-title')
            video_info['title'] = title_elem.find('strong').text.strip() if title_elem and title_elem.find('strong') else 'N/A'

            # Extract duration and quality
            metadata_span = soup.find('span', class_='metadata')
            if metadata_span:
                metadata_text = metadata_span.text.strip()
                duration_match = re.search(r'(\d+min)', metadata_text)
                quality_match = re.search(r'(\d+p)', metadata_text)
                video_info['duration'] = duration_match.group(1) if duration_match else 'N/A'
                video_info['quality'] = quality_match.group(1) if quality_match else 'N/A'
            else:
                video_info['duration'] = 'N/A'
                video_info['quality'] = 'N/A'

            # Extract view count
            view_count_match = metadata_span.text.strip().split(' ')[0] if metadata_span else None
            video_info['view_count'] = view_count_match.replace(',', '') if view_count_match and view_count_match.replace(',', '').isdigit() else 'N/A'

            # Extract rating
            rating_elem = soup.find('span', class_='rating-box value')
            video_info['rating'] = rating_elem.text.strip() if rating_elem else 'N/A'

            # Extract likes and dislikes
            likes_elem = soup.find('a', class_='vote-action-good')
            dislikes_elem = soup.find('a', class_='vote-action-bad')
            video_info['likes'] = likes_elem.find('span', class_='value').text.strip() if likes_elem and likes_elem.find('span', class_='value') else 'N/A'
            video_info['dislikes'] = dislikes_elem.find('span', class_='value').text.strip() if dislikes_elem and dislikes_elem.find('span', class_='value') else 'N/A'

            # Extract tags
            tags_elem = soup.find('div', class_='video-tags')
            tags = [tag.text.strip() for tag in tags_elem.find_all('a', class_='is-keyword') or [] if tag.text.strip()]
            video_info['tags'] = tags if tags else []

            # Extract embed URL
            embed_input = soup.find('input', id='copy-video-embed')
            video_info['embed_url'] = embed_input['value'] if embed_input else 'N/A'

            # Extract video description
            description_elem = soup.find('p', class_='video-description')
            video_info['description'] = description_elem.text.strip() if description_elem else 'N/A'

            # Extract comments
            comments_section = soup.find('div', id='tabComments')
            comments = []
            if comments_section:
                comment_nodes = comments_section.find_all('div', class_='thread-node')
                for node in comment_nodes:
                    poster = node.find('span', class_='thread-node-poster-name')
                    date = node.find('span', class_='thread-node-date')
                    message = node.find('div', class_='thread-node-message')
                    votes_up = node.find('span', class_='thread-node-nb-votes votes-up')
                    votes_down = node.find('span', class_='thread-node-nb-votes votes-down')
                    comments.append({
                        'user': poster.text.strip() if poster else 'N/A',
                        'date': date['title'] if date and date.get('title') else 'N/A',
                        'message': message.text.strip() if message else 'N/A',
                        'votes_up': votes_up.text.strip() if votes_up and votes_up.text.strip() != '0' else '0',
                        'votes_down': votes_down.text.strip() if votes_down and votes_down.text.strip() != '0' else '0'
                    })
            video_info['comments'] = comments

            # Extract video URLs and thumbnail from script tags
            video_info['video_url'] = 'N/A'
            video_info['high_url'] = 'N/A'
            video_info['low_url'] = 'N/A'
            video_info['thumbnail_url'] = 'N/A'
            for script in soup.find_all('script'):
                if script.string and 'html5player' in script.string:
                    content = script.string
                    video_url_match = re.search(r'setVideoURL\s*\(\s*[\'"](.*?/video-[^\'"]*)[\'"]\s*\)', content)
                    high_url_match = re.search(r'setVideoUrlHigh\s*\(\s*[\'"](https?://.*?\.mp4[^\'"]*)[\'"]\s*\)', content)
                    low_url_match = re.search(r'setVideoUrlLow\s*\(\s*[\'"](https?://.*?\.mp4[^\'"]*)[\'"]\s*\)', content)
                    thumb_match = re.search(r'setThumbUrl169\s*\(\s*[\'"](https?://.*?\.jpg[^\'"]*)[\'"]\s*\)', content)
                    if video_url_match:
                        video_info['video_url'] = self.BASE_URL + video_url_match.group(1)
                    if high_url_match:
                        video_info['high_url'] = high_url_match.group(1)
                    if low_url_match:
                        video_info['low_url'] = low_url_match.group(1)
                    if thumb_match:
                        video_info['thumbnail_url'] = thumb_match.group(1)
                    break

            return video_info

        except Exception as e:
            return {'error': str(e)}

    def fetch_pornstar_videos(self, name: str, page_number: Union[int, None] = None) -> dict:
        """
        Fetch videos selection for a given pornstar.
        
        Params:
            name: Pornstar name (required).
            page_number: Page number for paginated results (optional).
        """
        try:
            pornstar_name = name.replace(' ', '-').lower()
            url = f"{self.BASE_URL}/pornstar/{pornstar_name}"

            if page_number:
                url += f"/{page_number}"

            # Fetch the URL and check if the response is valid
            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve pornstar videos for name: {name}, Status Code: {response.status_code}'}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Ensure that the "thumb-block" divs are found
            thumb_blocks = soup.find_all('div', class_='thumb-block')
            if not thumb_blocks:
                return {'error': f'No video blocks found for pornstar: {name}'}

            posts = []
            for block in thumb_blocks:
                # Extract video URL
                video_link = block.find('a', href=True)
                video_url = video_link['href'] if video_link else None

                # Extract thumbnail image
                image_tag = block.find('img')
                image_url = image_tag['src'] if image_tag else None

                # Extract title
                title_tag = block.find('p', class_='title')
                title_link = title_tag.find('a', title=True) if title_tag else None
                title = title_link['title'] if title_link else None

                # Extract uploader name
                uploader_tag = block.find('div', class_='uploader')
                uploader_name_tag = uploader_tag.find('span', class_='name') if uploader_tag else None
                uploader = uploader_name_tag.text.strip() if uploader_name_tag else None

                # Extract views and duration (metadata)
                metadata_p = block.find('p', class_='metadata')
                metadata_span = metadata_p.find('span', class_='right') if metadata_p else None

                views = None
                if metadata_span:
                    metadata_parts = metadata_span.text.strip().split(' ')
                    if len(metadata_parts) > 0:
                        views = metadata_parts[0]

                duration_tag = metadata_p.find('span', class_='tb_obj-hd')
                duration = duration_tag.text.strip() if duration_tag else None

                # Extract resolution (HD or 1080p)
                resolution_tag = block.find('span', class_='tb_obj-hd')
                resolution = None
                if resolution_tag:
                    resolution_match = re.search(r'\d+p', resolution_tag.text)
                    resolution = resolution_match.group(0) if resolution_match else None

                if video_url and title:
                    posts.append({
                        'video_url': f"{self.BASE_URL}{video_url}" if video_url.startswith("/") else video_url,
                        'image_url': image_url,
                        'title': title,
                        'uploader': uploader,
                        'views': views,
                        'duration': duration,
                        'resolution': resolution,
                    })

            return {'name': name, 'videos': posts}

        except Exception as e:
            return {'error': str(e)}

    def fetch_todays_selection(self, date: str, page_number: Union[int, None] = None) -> dict:
        """
        Fetch today's selection for a given date (YYYY-MM-DD).
        
        Params:
            date: Date in YYYY-MM-DD format (required).
            page_number: Page number for paginated results (optional).
        """
        try:
            # Validate date format (YYYY-MM-DD)
            if not re.match(r"\d{4}-\d{2}-\d{2}", date):
                raise ValueError("Invalid date format. Use YYYY-MM-DD format.")

            # Construct the URL based on the date and optional page number
            url = f"{self.BASE_URL}/todays-selection/{date}"
            if page_number:
                url += f"/{page_number}"
            try:
                response = requests.get(url, headers=self.headers, proxies=self.proxies)
                if response.status_code != 200:
                    return {'error': f'Failed to retrieve best videos for date: {date}'}
                else:
                    html_content = response.text
            except Exception as e:
                return {'error': str(e)}

            videos_data = self.parse_html(html_content)
            return {'date': date, 'videos': videos_data}

        except Exception as e:
            return {'error': str(e)}

    def fetch_best_videos(
        self,
        date: str,
        page_number: int = None
    ) -> Dict[str, Union[str, List[Dict[str, Union[str, None]]]]]:
        """
        Fetch the best videos for a given date (in YYYY-MM format).
        Supports pagination similar to other functions.
        """
        # Validate the date format (YYYY-MM)
        if not re.match(r"\d{4}-\d{2}", date):
            return {'error': 'Invalid date format. Use YYYY-MM format.'}

        # Construct the best videos URL
        url = f"{self.BASE_URL}/best/{date}"

        if page_number:
            url += f"/{page_number}"

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve best videos for date: {date}'}
            else:
                html_content = response.text
        except Exception as e:
            return {'error': str(e)}

        videos_data = self.parse_html(html_content)
        return {'date': date, 'videos': videos_data}

    def get_tags(
        self,
        filter_by: str = 'all'  # Default is 'all', can be 'a', 'b', 'c', etc. or alphanumeric
    ) -> Dict[str, Union[str, List[Dict[str, Union[str, None]]]]]:

        # Determine URL based on filter
        if filter_by == 'all':
            url = f"{self.BASE_URL}/tags"
        elif filter_by == 'alphanumerical':
            url = f"{self.BASE_URL}/tags/09"  # Handle alphanumerical
        else:
            url = f"{self.BASE_URL}/tags/{filter_by}"  # Handle letters (a, b, c, etc.)

        try:
            response = requests.get(url)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve tags for filter: {filter_by}'}
            else:
                html_content = response.text
                soup = BeautifulSoup(html_content, 'html.parser')
                tags_list = []

                # Extract tag and count data
                tags = soup.find_all('li')
                for tag in tags:
                    tag_name = tag.find('a').text.strip() if tag.find('a') else None
                    tag_link = tag.find('a')['href'] if tag.find('a') else None
                    tag_count = tag.find('strong').text.strip() if tag.find('strong') else None

                    tags_list.append({
                        'tag': tag_name,
                        'link': tag_link,
                        'count': tag_count
                    })

                return {'tags': tags_list}
        
        except Exception as e:
            return {'error': str(e)}

    def fetch_hits(self, period: str = "", page_number: int = None) -> Dict[str, Union[str, List[Dict[str, Union[str, None]]]]]:
        """
        Fetch the hits for a given period (day, week, month, or ever).
        """
        valid_periods = {"", "day", "week", "month"}

        if period not in valid_periods:
            return {'error': f'Invalid period: {period}. Valid options: {", ".join(valid_periods)}'}

        # Construct the hits URL
        url = f"{self.BASE_URL}/hits/{period}"

        if page_number:
            url += f"/{page_number}"

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve hits data for period: {period}'}
            else:
                html_content = response.text
        except Exception as e:
            return {'error': str(e)}

        hits_data = self.parse_html(html_content)
        return {'period': period, 'hits': hits_data}
    
    def search(
        self,
        query: str,
        mode: str = "default",
        period: str = "ever",
        length: str = "all",
        quality: str = "all",
        page_number: int = None,
    ) -> Dict[str, Union[str, List[Dict[str, Union[str, None]]]]]:

        """
        Perform the search and return the results.
        Supports various query parameters and adheres to the URL syntax of xnxx.com.
        """
        # Validate input parameters

        valid_modes = {"default", "hits", "random"}
        valid_periods = {"ever", "year", "month"}
        valid_lengths = {"all", "0-10min", "10min+", "10-20min", "20min+"}
        valid_qualities = {"all", "hd-only", "fullhd"}

        if mode not in valid_modes:
            return {'error': f'Invalid mode: {mode}. Valid options: {", ".join(valid_modes)}'}
        if period not in valid_periods:
            return {'error': f'Invalid period: {period}. Valid options: {", ".join(valid_periods)}'}
        if length not in valid_lengths:
            return {'error': f'Invalid length: {length}. Valid options: {", ".join(valid_lengths)}'}
        if quality not in valid_qualities:
            return {'error': f'Invalid quality: {quality}. Valid options: {", ".join(valid_qualities)}'}

        # Build the search URL
        url_parts = [self.BASE_URL, "search"]

        if mode != "default":
            url_parts.append(mode)

        if period != "ever":
            url_parts.append(period)

        if quality != "all":
            url_parts.append(quality)

        url_parts.append(query.replace(" ", "+"))

        if page_number:
            url_parts.append(str(page_number))

        search_url = "/".join(url_parts)

        try:
            response = requests.get(search_url)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve search results for query: {query}'}
            else:
                html_content = response.text
        except Exception as e:
            return {'error': str(e)}

        posts = self.parse_html(html_content)
        return {'query': query, 'posts': posts}


    def parse_html(self, html_content: str) -> List[Dict[str, Union[str, None]]]:
        """
        Parse the HTML content to extract video metadata.
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        thumb_blocks = soup.find_all('div', class_='thumb-block')
        posts = []

        for block in thumb_blocks:
            video_link = block.find('a', href=True)
            video_url = video_link['href'] if video_link else None

            image_tag = block.find('img', {'data-src': True})
            image_url = image_tag['data-src'] if image_tag else None

            title_tag = block.find('p')
            title_link = title_tag.find('a', title=True) if title_tag else None
            title = title_link['title'] if title_link else None

            uploader_tag = block.find('div', class_='uploader')
            uploader_name_tag = uploader_tag.find('span', class_='name') if uploader_tag else None
            uploader = uploader_name_tag.text.strip() if uploader_name_tag else None

            metadata_p = block.find('p', class_='metadata')
            metadata_span = metadata_p.find('span', class_='right') if metadata_p else None

            views = None
            rating = None
            if metadata_span:
                metadata_parts = metadata_span.text.strip().split(' ')
                if len(metadata_parts) > 0:
                    views = metadata_parts[0]
                if len(metadata_parts) > 1:
                    rating = metadata_parts[1]

            resolution_tag = block.find('span', class_='video-hd')
            resolution = None
            if resolution_tag:
                resolution_match = re.search(r'\d+p', resolution_tag.text)
                resolution = resolution_match.group(0) if resolution_match else None

            if video_url and title:
                posts.append({
                    'video_url': f"{self.BASE_URL}{video_url}" if video_url.startswith("/") else video_url,
                    'image_url': image_url,
                    'title': title,
                    'uploader': uploader,
                    'views': views,
                    'rating': rating,
                    'resolution': resolution,
                })

        return posts