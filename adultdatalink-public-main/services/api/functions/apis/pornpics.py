import re
import requests
from bs4 import BeautifulSoup
from typing import Union, Dict, Optional, Any


class PornPicsApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.pornpics.com"
        self.TAGS_URL  = "/tags"
        self.IMAGE_URL = 'cdni.pornpics.com/'
        self.headers = headers
        self.proxies = proxies

    def scrape_pornpics(self, tag_name: str):
        url = f'{self.BASE_URL}/tags/{tag_name.replace(" ", "-").lower()}/'
        response = requests.get(url, headers=self.headers, proxies=self.proxies)
        pattern = re.compile(r'https://cdni\.pornpics\.com/[^"\']+')
        matches = pattern.findall(response.text)
        return matches

    def scrape_pp_tag_urls(self, tag_name: Union[str, None] = None):
        html_content = ''
        try:
            response = requests.get(f'{self.BASE_URL}/tags/{tag_name.replace(" ", "-").lower()}/', headers=self.headers, proxies=self.proxies)
            if response.status_code == 200:
                html_content = response.text
            else:
                response = requests.get(f'{self.BASE_URL}/{tag_name.replace(" ", "-").lower()}/', headers=self.headers, proxies=self.proxies)
                if response.status_code == 200:
                    html_content = response.text
                else:
                    return {'error': 'Failed to retrieve content from both URLs'}
        except Exception as e:
            return {'error': str(e)}

        if html_content:
            soup = BeautifulSoup(html_content, 'html.parser')
            list_items = soup.find_all('li', class_='thumbwook')
            dict_list_items = [{'gallery_url': item.a.get('href'), 'image_url': item.img.get('data-src'), 'title': item.img.get('alt')} for item in list_items]
            
            info = {
                'tag': tag_name,
                'link_list': dict_list_items
            }
            return info
        else:
            return {'error': 'No HTML content to parse'}

    def scrape_pp_gallery(self, gallery: Union[str, None] = None):
        if 'pornpics.com' in gallery:

            html_content = requests.get(gallery, headers=self.headers, proxies=self.proxies).text
            soup = BeautifulSoup(html_content, 'html.parser')
            list_items = soup.find_all('li', class_='thumbwook')
            tuple_list_items = [item.img.get('data-src') for item in list_items]

            info_views = int(soup.find('span', class_='info-views').text.split(':')[1].replace(',', '').replace(' ', ''))
            info_rating = int(soup.find('span', class_='rate-count').text.split('%')[0])

            inner_div = soup.find_all('div', class_='gallery-info__item tags')[1].find('div', class_='gallery-info__content')
            tags = [(tag.get('href'), tag.get('title')) for tag in inner_div.find_all('a')]
            
            info = {
                'gallery': gallery,
                'views': info_views,
                'tags': tags,
                'rating': info_rating,
                'link_list': tuple_list_items
            }

            return info

        else:
            return {'error': f'Not a valid pornpics url; {gallery_url}'}
            
    def search_pornpics(self, query: str):
        """
        Search PornPics for galleries based on the query, retrieve the HTML and parse the posts (galleries).
        """
        search_url = f'{self.BASE_URL}/?q={query.replace(" ", "%20")}'
        try:
            response = requests.get(search_url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve search results for query: {query}'}

            html_content = response.text
            soup = BeautifulSoup(html_content, 'html.parser')

            # Parse the posts (galleries) from the HTML
            list_items = soup.find_all('li', class_='thumbwook')
            posts = [
                {
                    'gallery_url': item.a.get('href'),
                    'image_url': item.img.get('data-src'),
                    'title': item.img.get('alt')
                }
                for item in list_items
            ]

            # Return the parsed posts
            return {
                'query': query,
                'posts': posts
            }

        except Exception as e:
            return {'error': str(e)}

    def scrape_pp_filter(self, filter_type: str = "popular", time_filter: str = "weekly"):
        """
        Scrape galleries from PornPics using sorting filters (popular, recent, etc.) and time ranges.

        Args:
            filter_type (str): One of ['popular', 'recent', 'rating', 'likes', 'views', 'comments']
            time_filter (str): One of ['weekly', 'month', 'all-time']

        Returns:
            dict: Parsed gallery list with metadata or error message.
        """
        valid_filters = {"popular", "recent", "rating", "likes", "views", "comments"}
        valid_times = {"weekly", "month", "all-time"}

        if filter_type not in valid_filters:
            return {"error": f"Invalid filter_type. Must be one of: {', '.join(valid_filters)}"}
        if time_filter not in valid_times:
            return {"error": f"Invalid time_filter. Must be one of: {', '.join(valid_times)}"}

        # Build URL
        base = f"{self.BASE_URL}/{filter_type}"
        if time_filter != "weekly":
            url = f"{base}/{time_filter}/"
        else:
            url = f"{base}/"

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {"error": f"Failed to fetch {url}. Status: {response.status_code}"}

            soup = BeautifulSoup(response.text, 'html.parser')
            items = soup.find_all('li', class_='thumbwook')

            galleries = [
                {
                    "gallery_url": item.a.get("href"),
                    "image_url": item.img.get("data-src") or item.img.get("src"),
                    "title": item.img.get("alt", "").strip()
                }
                for item in items if item.a and item.img
            ]

            return {
                "filter": filter_type,
                "time": time_filter,
                "total": len(galleries),
                "galleries": galleries
            }

        except Exception as e:
            return {"error": str(e)}

    def search_pornstars_with_filters(
        self,
        orientation: Optional[str] = None,
        gender: Optional[str] = None,
        body: Optional[str] = None,
        hair: Optional[str] = None,
        tits: Optional[str] = None,
        ethnicity: Optional[str] = None,
        nationality: Optional[str] = None,
        age: Optional[str] = None,
        sort: Optional[str] = None,
        page: int = 1
    ) -> Dict[str, Any]:
        """
        Search pornstars using all available filters and pagination.
        """
        base = f"{self.BASE_URL}/pornstars"
        if page > 1:
            base += f"/{page}"

        params = []
        if orientation and orientation != "straight":
            params.append(f"orientation={orientation}")
        if gender:
            params.append(f"gender={gender}")
        if body:
            params.append(f"body={body}")
        if hair:
            params.append(f"hair={hair}")
        if tits:
            params.append(f"tits={tits}")
        if ethnicity:
            params.append(f"ethnicity={ethnicity}")
        if nationality:
            params.append(f"nationality={nationality}")
        if age:
            params.append(f"age={age}")
        if sort and sort != "popular":
            params.append(f"s={sort}")

        url = f"{base}/?" + "&".join(params) if params else f"{base}/"

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {"error": f"Failed to fetch {url}"}

            soup = BeautifulSoup(response.text, 'html.parser')
            items = soup.find_all('li', class_='thumbwook')

            pornstars = []
            for item in items:
                a = item.find('a', class_='rel-link')
                if not a:
                    continue
                name_span = a.find('span', class_='m-name')
                flag_span = a.find('span', class_='m-flag')
                gcount = a.find('span', class_='g-count')
                img = item.find('img')

                name = name_span.text.strip() if name_span else ""
                flag = flag_span['title'] if flag_span and 'title' in flag_span.attrs else None
                galleries = int(gcount.text.replace(',', '').split()[0]) if gcount else 0
                image = img['data-src'] if img and 'data-src' in img.attrs else None

                pornstars.append({
                    "name": name,
                    "url": self.BASE_URL + a['href'],
                    "galleries": galleries,
                    "flag": flag,
                    "image": image
                })

            return {
                "page": page,
                "total": len(pornstars),
                "filters": {k: v for k, v in locals().items() if v and k not in ['self', 'page', 'sort']},
                "pornstars": pornstars
            }

        except Exception as e:
            return {"error": str(e)}

    def get_pornstars_list(self, letter: Optional[str] = None, orientation: Optional[str] = None) -> Dict[str, Any]:
        """
        Get large list of pornstars without images (optimized for bulk).
        """
        path = "/pornstars/list"
        if orientation and orientation != "straight":
            path = f"/{orientation}{path}"
        if letter:
            path += f"/{letter}"

        url = f"{self.BASE_URL}{path}/"

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies)
            if response.status_code != 200:
                return {"error": f"Failed to fetch {url}"}

            soup = BeautifulSoup(response.text, 'html.parser')
            items = soup.find_all('div', class_='list-item')

            pornstars = []
            for item in items:
                a = item.find('a')
                if not a:
                    continue
                name = a.text.split('(')[0].strip()
                galleries = int(a.text.split('(')[1].replace(')', '').replace(',', '')) if '(' in a.text else 0

                pornstars.append({
                    "name": name,
                    "url": self.BASE_URL + a['href'],
                    "galleries": galleries
                })

            return {
                "total": len(pornstars),
                "letter": letter,
                "orientation": orientation,
                "pornstars": pornstars
            }

        except Exception as e:
            return {"error": str(e)}