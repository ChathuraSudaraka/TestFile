import re
import requests
from bs4 import BeautifulSoup
from typing import Union


class FreeonesApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.freeones.com"
        self.THUMBNAIL_URL = 'https://thumbs.freeones.com/'
        self.headers = headers
        self.proxies = proxies
        

    def scrape_model_bio(self, model_name: Union[str, None] = None):
        model_name = model_name.replace(' ', '-').lower()
        html_content = requests.get(f'{self.BASE_URL}/{model_name}/bio/', headers=self.headers, proxies=self.proxies).text
        soup = BeautifulSoup(html_content, 'html.parser')

        try:

            personal_info = soup.find_all('ul', class_='profile-meta-list')[0]
            model_info = {}
            for li in personal_info.find_all("li", class_='hide-on-edit'):
                key_element = li.find_all('span')[0]
                key = key_element.text.strip().replace(':', '').replace(' ', '-').lower()

                value_elements = li.find_all('span', class_='text-underline-always')
                if len(value_elements) > 0:
                    value = value_elements[0].text.strip()
                else:
                    value = 'None'

                model_info[key] = value

            appearence = soup.find_all('ul', class_='profile-meta-list')[1]
            model_appearence = {}
            for li in appearence.find_all("li", class_='hide-on-edit'):
                key_element = li.find_all('span')[0]
                key = key_element.text.strip().replace(':', '').replace(' ', '-').lower()
                value_elements = li.find_all('span', class_='text-underline-always')
                if len(value_elements) > 0:
                    value = value_elements[0].text.strip()
                else:
                    value = 'None'

                model_appearence[key] = value

            image_url = soup.find('img', class_='img-fluid')['src']
            rank = soup.find_all('p', class_='heading text-center p-1 mb-0 font-bold w-full')[4].text.strip().split(':')[1].replace(' ', '')

            model_info['appearence'] = model_appearence
            model_info['image_url'] = image_url
            model_info['rank'] = rank

            return model_info

        except IndexError:
            return {'error': 'Pornstar not found'}
