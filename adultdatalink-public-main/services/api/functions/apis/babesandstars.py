import re
import requests
from bs4 import BeautifulSoup
from typing import Union, Dict
from urllib.parse import urljoin


class BabesAndStarsApi(object):
    def __init__(self, proxies: Union[dict, None] = None):
        self.BASE_URL = "https://www.babesandstars.com"
        self.HEADERS = {
            "Content-Type": "text/html; charset=UTF-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 GLS/100.10.9939.100"
        }

        self.proxies = proxies

    def search_model_by_features(
        self, 
        year1: Union[str, None] = "", 
        year2: Union[str, None] = "", 
        eyes: Union[str, None] = "", 
        hair: Union[str, None] = "", 
        ethnicity: Union[str, None] = "", 
        country: Union[str, None] = "", 
        height1: Union[str, None] = "", 
        height2: Union[str, None] = "", 
        weight1: Union[str, None] = "", 
        weight2: Union[str, None] = "", 
        boobs: Union[str, None] = ""
    ) -> Dict:

        base_search_url = f"{self.BASE_URL}/search/"
        params = {
            "year1": year1 or "",
            "year2": year2 or "",
            "eyes": eyes or "",
            "hair": hair or "",
            "ethnicity": ethnicity or "",
            "country": country or "",
            "height1": height1 or "",
            "height2": height2 or "",
            "weight1": weight1 or "",
            "weight2": weight2 or "",
            "boobs": boobs or ""
        }
        
        # Remove empty parameters and construct query string
        filtered_params = {k: v for k, v in params.items() if v}
        search_url = f"{base_search_url}?{'&'.join(f'{k}={v}' for k, v in filtered_params.items())}"

        # Make the request
        response = requests.get(search_url, headers=self.HEADERS, proxies=self.proxies)
        
        if response.status_code != 200:
            return {
                "status": "error",
                "message": f"Request failed with status code {response.status_code}",
                "code": response.status_code
            }

        # Parse the HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        items_div = soup.find('div', class_='items')
        
        if not items_div:
            return {
                "status": "success",
                "message": "No results found",
                "results": [],
                "code": 200
            }

        # Extract all items
        results = []
        for item in items_div.find_all('div', class_='item'):
            model_data = {}
            
            # Extract from thumb section
            thumb = item.find('div', class_='thumb')
            if thumb:
                link = thumb.find('a')
                if link:
                    # model_data['url'] = urljoin(self.BASE_URL, link['href'])
                    model_data['name'] = link.find('div', class_='name').text.strip() if link.find('div', class_='name') else ''
                    # img = link.find('img')
                    # model_data['thumbnail'] = img['src'] if img else ''
                
                # Extract more-info section
                more_info = thumb.find('div', class_='more-info')
                if more_info:
                    model_data['aliases'] = more_info.find('div', class_='aliases').find('span').text.strip() if more_info.find('div', class_='aliases') else ''
                    model_data['country'] = more_info.find('div', class_='country').find('span').text.strip() if more_info.find('div', class_='country') else ''
                    model_data['ethnicity'] = more_info.find('div', class_='ethnicity').find('span').text.strip() if more_info.find('div', class_='ethnicity') else ''
                    model_data['birthday'] = more_info.find('div', class_='birthday').find('span').text.strip() if more_info.find('div', class_='birthday') else ''
                    
                    # Eye and Hair
                    eye_hair_row = more_info.find('div', class_='row')
                    if eye_hair_row:
                        model_data['eyes'] = eye_hair_row.find('div', class_='eye').find('span').text.strip() if eye_hair_row.find('div', class_='eye') else ''
                        model_data['hair'] = eye_hair_row.find('div', class_='hair').find('span').text.strip() if eye_hair_row.find('div', class_='hair') else ''
                    
                    # Height and Weight
                    height_weight_row = more_info.find_all('div', class_='row')[1] if len(more_info.find_all('div', class_='row')) > 1 else None
                    if height_weight_row:
                        model_data['height'] = height_weight_row.find('div', class_='height').find('span').text.strip() if height_weight_row.find('div', class_='height') else ''
                        model_data['weight'] = height_weight_row.find('div', class_='weight').find('span').text.strip() if height_weight_row.find('div', class_='weight') else ''
                    
                    model_data['measurements'] = more_info.find('div', class_='measurements').find('span').text.strip() if more_info.find('div', class_='measurements') else ''
                    model_data['cup'] = more_info.find('div', class_='cup').find('span').text.strip() if more_info.find('div', class_='cup') else ''

            # Extract from description section
            description = item.find('div', class_='description')
            if description:
                model_data['last_update'] = description.find('div').text.replace('Last Update: ', '').strip() if description.find('div') else ''
                
                desc_row = description.find('div', class_='row')
                if desc_row:
                    videos = desc_row.find('div', class_='videos')
                    model_data['videos'] = videos.text.replace('Videos: ', '').strip() if videos else '0'
                    galleries = desc_row.find('div', class_='galleries')
                    model_data['galleries'] = galleries.text.replace('Galleries: ', '').strip() if galleries else '0'

            results.append(model_data)

        return {
            "results": results,
            "code": 200
        }