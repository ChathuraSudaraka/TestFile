import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
import re
import json
from datetime import datetime

class SpankBangApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "http://spankbang.com"
        self.headers = headers if headers else {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.proxies = proxies

    def scrape_videos(self, section: str = 'recommended', quality: str = None, min_duration: int = None, page: int = 1) -> List[Dict]:
        """
        Scrape videos from SpankBang sections with optional filters.

        Parameters:
        - section: 'recommended' (home), 'trending', 'new', 'popular' (default: 'recommended')
        - quality: '720' for hd, '1080' for fhd, '4k' for uhd
        - min_duration: 10, 20, 40 for 10+ min, 20+ min, 40+ min
        - page: Page number (default: 1)

        Returns list of video dictionaries with thumbnail, preview, title, views, duration, like_percentage, video_url
        """
        try:
            # Construct URL based on section
            if section == 'recommended':
                url = self.BASE_URL + '/'
            elif section == 'trending':
                url = self.BASE_URL + '/trending_videos/'
            elif section == 'new':
                url = self.BASE_URL + '/new_videos/'
            elif section == 'popular':
                url = self.BASE_URL + '/most_popular/'
            else:
                raise ValueError("Invalid section. Choose from 'recommended', 'trending', 'new', 'popular'")

            # Pagination
            if page > 1:
                url += str(page) + '/'

            # Query params
            params = {}
            if quality:
                q_map = {'720': 'hd', '1080': 'fhd', '4k': 'uhd'}
                params['q'] = q_map.get(quality, '')
            if min_duration:
                params['d'] = str(min_duration)

            if params:
                url += '?' + '&'.join(f"{k}={v}" for k, v in params.items())

            # Fetch page
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Find video items
            video_items = soup.find_all('div', class_='video-item')

            videos = []
            for item in video_items:
                a_thumb = item.find('a', class_='thumb')
                if not a_thumb:
                    continue

                video_url = self.BASE_URL + a_thumb['href']

                img = a_thumb.find('img')
                if not img:
                    continue

                thumbnail = img.get('data-src') or img.get('src', 'N/A')
                preview = img.get('data-preview', 'N/A')
                title = img.get('alt', 'N/A')

                duration_span = a_thumb.find('span', class_='video-badge l')
                duration = duration_span.text.strip() if duration_span else 'N/A'

                views = 'N/A'
                like_percentage = 'N/A'

                info_div = item.find('div', class_='responsive-page mt-1.5')  # Based on provided HTML
                if info_div:
                    views_span = info_div.find('span', {'data-testid': 'views'})
                    if views_span:
                        views = views_span.find('span', class_='md:text-body-md').text.strip() if views_span.find('span', class_='md:text-body-md') else 'N/A'

                    rates_span = info_div.find('span', {'data-testid': 'rates'})
                    if rates_span:
                        like_percentage = rates_span.find('span', class_='md:text-body-md').text.strip() if rates_span.find('span', class_='md:text-body-md') else 'N/A'

                videos.append({
                    'thumbnail': thumbnail,
                    'preview': preview,
                    'title': title,
                    'views': views,
                    'duration': duration,
                    'like_percentage': like_percentage,
                    'video_url': video_url
                })

            return videos

        except requests.RequestException as e:
            print(f"Request error: {e}")
            return []