import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs, unquote, quote_plus
from typing import Union


class DuckDuckGoApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://duckduckgo.com"
        self.headers = headers
        self.proxies = proxies

        self.target_platforms = [
            'instagram.com',
            'twitter.com',
            'x.com',
            'pornhub.com',
            'onlyfans.com',
            'xvideos.com',
            'facebook.com',
            'xnxx.com',
            'tiktok.com'
        ]

    def scrape_model_information(self, model_name: Union[str, None] = None):
        if not model_name:
            return {'error': 'No model name provided'}

        model_name = model_name.lower().strip()
        encoded_name = quote_plus(model_name)
        results = {}

        try:
            search_url = f'{self.BASE_URL}/html/?q={encoded_name}'
            response = requests.get(search_url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')
            links = soup.find_all('a')

            for link in links:
                href = link.get('href')
                if not href:
                    continue

                clean_url = self._clean_url(href)
                if not clean_url:
                    continue

                for platform in self.target_platforms:
                    if platform in clean_url:
                        if platform not in results:
                            results[platform] = []
                        if not any(entry['url'] == clean_url for entry in results[platform]):
                            results[platform].append({'url': clean_url})

            if not results:
                return {'error': 'No relevant social media profiles found'}

            return results

        except requests.RequestException as e:
            return {'error': f'Failed to fetch data: {str(e)}'}
        except Exception as e:
            return {'error': f'An error occurred: {str(e)}'}

    def _clean_url(self, url: str) -> Union[str, None]:
        """Clean and validate DuckDuckGo redirect URLs."""
        try:
            if 'duckduckgo.com/l/' in url:
                parsed = urlparse(url)
                qs = parse_qs(parsed.query)
                if 'uddg' in qs:
                    return unquote(qs['uddg'][0])
            elif url.startswith("http"):
                return url
            return None
        except Exception:
            return None
