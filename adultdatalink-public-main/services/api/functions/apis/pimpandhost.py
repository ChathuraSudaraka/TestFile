import re
import requests
from bs4 import BeautifulSoup
from typing import Union


class PimpAndHostApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://pimpandhost.com"
        self.headers = headers
        self.proxies = proxies

    def get_categories(self, filter_: Union[str, None] = None):
        if filter_ is None:
            url = f"{self.BASE_URL}/site/category"
            category_type = 'trending'
        elif filter_ == '*':
            url = f"{self.BASE_URL}/site/category?filter=*"
            category_type = 'all'
        else:
            if filter_.isalpha() and len(filter_) == 1:
                url = f"{self.BASE_URL}/site/category?filter={filter_.lower()}"
                category_type = 'alphabetical'
            else:
                return {"error": "Invalid filter. Must be None, '*', or a single alphabetic character."}

        response = requests.get(url, headers=self.headers, proxies=self.proxies)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            categories_row = soup.find('div', class_='row categories')
            if not categories_row:
                return {"error": "Categories section not found."}

            category_columns = categories_row.find_all('div', class_='col-sm-4')
            data_dict = {'category_type': category_type, 'categories': []}

            for column in category_columns:
                anchors = column.find_all('a')
                for anchor in anchors:
                    category_name = anchor.text.strip()
                    category_url = anchor.get('href', '')
                    data_dict['categories'].append({
                        'name': category_name,
                        'url': f"{self.BASE_URL}{category_url}"
                    })

            return data_dict
        else:
            return {"error": f"Failed to fetch data. Status code: {response.status_code}"}

    def get_pornstars(self, filter_: Union[str, None] = None):
        if filter_ is None:
            url = f"{self.BASE_URL}/site/pornstar"
            category_type = 'trending'
        else:
            if filter_.isalpha() and len(filter_) == 1:
                url = f"{self.BASE_URL}/site/pornstar?filter={filter_.lower()}"
                category_type = 'alphabetical'
            else:
                return {"error": "Invalid filter. Must be None, '*', or a single alphabetic character."}

        response = requests.get(url, headers=self.headers, proxies=self.proxies)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            pornstars = soup.find('div', class_='pornstars')
            if not pornstars:
                return {"error": "pornstars section not found."}

            pornstar_divs = pornstars.find_all('div', class_='pornstar')
            data_dict = {'category_type': category_type, 'pornstars': []}
            for model_div in pornstar_divs:
                anchor = model_div.find('a')
                if anchor:
                    model_name = anchor.find('h2').text.strip()
                    model_url = anchor.get('href', '')
                    img_tag = anchor.find('img')
                    img_src = img_tag['src'] if img_tag else ''
                    data_dict['pornstars'].append({
                        'name': model_name,
                        'url': f"{self.BASE_URL}{model_url}",
                        'image': img_src.replace('//', '')
                    })


            return data_dict
        else:
            return {"error": f"Failed to fetch data. Status code: {response.status_code}"}

    def scrape_pornstar_media(self, pornstar: Union[str, None] = None, page: Union[int, None] = None, per_page: Union[int, None] = None):
        pornstar = pornstar.strip().replace(' ', '+') if pornstar else ''
        url = f"{self.BASE_URL}/pornstar/{pornstar}?page={page}&per-page={per_page}"
        return self._scrape_media(url)

    def scrape_trending_images(self):
        return self._scrape_media(f"{self.BASE_URL}/site/trending")

    def scrape_gifs(self, page: Union[int, None] = None, per_page: Union[int, None] = None):
        url = f"{self.BASE_URL}/s/gif?page={page}&per-page={per_page}"
        return self._scrape_media(url)

    def scrape_category_media(self, category: Union[str, None] = None, page: Union[int, None] = None, per_page: Union[int, None] = None):
        category = category.strip().replace(' ', '+') if category else ''
        url = f"{self.BASE_URL}/category/{category}?page={page}&per-page={per_page}"
        return self._scrape_media(url)

    def _scrape_media(self, url):
        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            soup = BeautifulSoup(response.text, 'html.parser')
            image_blocks = soup.find_all('div', class_='image-block')

            data_dict = {'media': []}
            for block in image_blocks:
                image_wrapper = block.find('a', class_='image-wrapper')
                image_data = {
                    'href': image_wrapper.get('href', '') if image_wrapper else '',
                    'src': image_wrapper.get('data-src', '').replace('//', '') if image_wrapper else '',
                    'image_name': image_wrapper.get('data-filename', '') if image_wrapper else '',
                    'user_url': (block.find('a', href=lambda href: href and 'album/user' in href) or {}).get('href', '')
                }
                data_dict['media'].append(image_data)

            return data_dict

        except Exception as exc:
            return {'error': str(exc)}


if __name__ == '__main__':
    paha = PimpAndHostApi()
