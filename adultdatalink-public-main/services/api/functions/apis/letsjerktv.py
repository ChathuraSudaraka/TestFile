import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union

class LetsJerkApi:
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://letsjerk.tv"
        self.headers = headers
        self.proxies = proxies




    def scrape_categories(self, page: int = 0):
        """Scrape categories from the categories page."""
        response = requests.get(f'{self.BASE_URL}/categories/page/{str(page)}', headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.content, 'html.parser')

        categories = {'categories':[]}

        category_items = soup.find_all('li', class_='taxonomy-item', style="list-style-type: none;")
        
        for item in category_items:
            category_link = item.find('a', class_='th')['href']
            category_name = item.find('div', class_='taxonomy-name').text.strip()
            category_image = item.find('img', class_='lazy')['data-original']
            video_count = item.find('div', class_='number').text.strip()

            categories['categories'].append({
                'category_name': category_name,
                'category_link': category_link,
                'category_image': category_image,
                'video_count': video_count
            })

        return categories

    def search_videos(self, query: str, page: int = 0):
        """Search for videos based on a query and return parsed results."""
        search_url = f'{self.BASE_URL}/?s={query}&page={page}'
        response = requests.get(search_url, headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.content, 'html.parser')

        list_items = soup.find_all('li', style="list-style-type: none;")
        videos = {'videos': []}

        for item in list_items:
            video_info = self.extract_video_info(item)
            if video_info:
                videos['videos'].append(video_info)

        return videos


    def scrape_category_videos(self, category: str = '', page: int = 0):
        """Scrape video information from the main page."""
        response = requests.get(f'{self.BASE_URL}/category1/{category}/page/{str(page)}', headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.content, 'html.parser')

        list_items = soup.find_all('li', style="list-style-type: none;")
        videos = {'videos': []}

        for item in list_items:
            video_info = self.extract_video_info(item)
            if video_info:
                videos['videos'].append(video_info)

        return videos 

    def scrape_video_feed(self, page: int = 0):
        """Scrape video information from the main page."""
        response = requests.get(f'{self.BASE_URL}/page/{str(page)}', headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.content, 'html.parser')

        list_items = soup.find_all('li', style="list-style-type: none;")
        videos = {'videos': []}

        for item in list_items:
            video_info = self.extract_video_info(item)
            if video_info:
                videos['videos'].append(video_info)

        return videos

    def scrape_video_info_from_url(self, video_url):
        """Scrape detailed video information, including download URL, embed URL, thumbnail, and related videos from a given URL."""
        response = requests.get(video_url, headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.content, 'html.parser')

        try:
            # Main video details
            title = soup.find('span', class_='title').text.strip()
            iframe = soup.find('div', class_='video-container').find('iframe')
            iframe_src = iframe['src'] if iframe else None
            tools_cats = soup.find_all('div', class_='tools_cat')
            
            # Extract download URL
            download_link = soup.find('div', class_='vpage_premium_bar')
            download_url = download_link.find('a')['href'] if download_link else None
            
            # Convert embed URL to download URL if necessary
            embed_url = iframe_src
            if embed_url and 'mega.nz/embed/' in embed_url:
                download_url = embed_url.replace('mega.nz/embed/', 'mega.nz/file/')
            elif download_url and 'mega.nz/file/' in download_url:
                embed_url = download_url.replace('mega.nz/file/', 'mega.nz/embed/')
                
            # Extract thumbnail
            thumbnail = None
            related_video = soup.find('div', id='related_videos')
            if related_video:
                first_related = related_video.find('li', style="list-style-type: none;")
                if first_related:
                    thumbnail = first_related.find('img', class_='lazy')['data-original']

            tags = []
            categories = []

            for div in tools_cats:
                links = div.find_all('a')
                for link in links:
                    if 'tag' in link.get('rel', []):
                        tags.append(link.text.strip())
                    elif 'tcategory' in link.get('rel', []):
                        categories.append(link.text.strip())

            related_videos_section = soup.find('div', id='related_videos')
            related_videos = []

            if related_videos_section:
                list_items = related_videos_section.find_all('li', style="list-style-type: none;")
                for item in list_items:
                    related_video_info = self.extract_video_info(item)
                    if related_video_info:
                        related_videos.append(related_video_info)

            return {
                'title': title,
                'iframe_src': iframe_src,
                'embed_url': embed_url,
                'download_url': download_url,
                'thumbnail': thumbnail,
                'tags': tags,
                'categories': categories,
                'related_videos': related_videos
            }

        except AttributeError:
            return None

    def scrape_pornstars(self, page: int = 0):
        """Scrape models (performers) from the models page."""
        response = requests.get(f'{self.BASE_URL}/pornstars/page/{str(page)}', headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.content, 'html.parser')

        models = {'models': []}

        model_items = soup.find_all('div', class_='performer-item')

        for item in model_items:
            try:
                model_name = item.find('span', class_='performer-name').text.strip()
                model_link = item.find('a', class_='outline')['href']
                model_image = item.find('img', class_='lazy')['data-original']
                video_count = item.find('span', class_='count').text.strip()

                models['models'].append({
                    'model_name': model_name,
                    'model_link': model_link,
                    'model_image': model_image,
                    'video_count': video_count
                })
            except AttributeError:
                continue

        return models

    def scrape_pornstar_videos(self, pornstar_url: str, page: int = 0):
        """Scrape videos from a specific model's page."""
        response = requests.get(f'{pornstar_url}/page/{str(page)}', headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.content, 'html.parser')

        videos = {'videos': []}

        video_items = soup.find_all('li', style="list-style-type: none;")

        for item in video_items:
            try:
                video_title = item.find('em', class_='title').text.strip()
                video_link = item.find('a', class_='th')['href']
                thumbnail = item.find('img', class_='lazy')['data-original']
                rating = item.find('em', class_='rate_thumb').find('em').text.strip()
                quality = item.find('i', class_='quality').text.strip()
                duration = item.find('em', class_='time_thumb').find('em').text.strip()

                videos['videos'].append({
                    'title': video_title,
                    'video_link': video_link,
                    'thumbnail': thumbnail,
                    'rating': rating,
                    'quality': quality,
                    'duration': duration
                })
            except AttributeError:
                continue

        return videos

    def extract_video_info(self, item):
        """Extract details of a single video from the provided HTML element."""
        try:
            video_link = item.find('a', class_='th')['href']
            title = item.find('a', class_='th')['title']
            thumbnail = item.find('img', class_='lazy')['data-original']
            rating = item.find('em', class_='rate_thumb').find('em').text.strip()
            quality = item.find('em', class_='time_thumb').find('i', class_='quality').text.strip()
            duration = item.find('em', class_='time_thumb').find('em').text.strip()

            return {
                'title': title,
                'video_link': video_link,
                'thumbnail': thumbnail,
                'rating': rating,
                'quality': quality,
                'duration': duration
            }
        except AttributeError:
            return None