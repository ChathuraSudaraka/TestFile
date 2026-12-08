import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union, Set
import re
import time
from functools import lru_cache


class BoobpediaApi(object):
    # Valid cup sizes based on Boobpedia's structure
    VALID_CUP_SIZES = {
        'single': {'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z'},
        'double': {'DD', 'EE', 'FF', 'GG', 'HH', 'II', 'JJ', 'KK', 'LL', 'MM', 'NN', 'OO', 'PP', 'QQ', 'RR', 'SS', 'TT', 'UU', 'VV', 'WW', 'XX', 'YY', 'ZZ'},
        'triple': {'DDD', 'EEE', 'FFF', 'GGG', 'HHH', 'III', 'JJJ', 'KKK', 'LLL', 'MMM', 'NNN', 'OOO', 'PPP', 'QQQ', 'RRR', 'SSS', 'TTT', 'UUU', 'VVV', 'WWW', 'XXX', 'YYY', 'ZZZ'},
        'metric': {'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z'}
    }
    # Valid band sizes for bra sizes (common range based on typical bra sizing)
    VALID_BAND_SIZES = {str(i) for i in range(26, 61, 2)}  # 26 to 60, even numbers
    # Valid other categories
    VALID_OTHER_CATEGORIES = {
        'Natural boobs', 'Enhanced boobs', 'Silicone implants', 'Saline implants', 'String implants', 'Missile boobs',
        'Long nipples', 'Puffy nipples', 'Pierced nipples', 'Inverted nipples',
        'Large areolas', 'Small areolas'
    }

    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None, delay: float = 1.0):
        self.BASE_URL = "https://www.boobpedia.com"
        self.headers = headers if headers else {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Origin': 'https://www.boobpedia.com',
            'Referer': 'https://www.boobpedia.com'
        }
        self.proxies = proxies
        self.delay = delay  # Delay between requests in seconds

    def normalize_category(self, category: str) -> str:
        """
        Normalize user-provided category input to match Boobpedia's category format.

        Parameters:
        - category: User-provided category (e.g., 'DD', '32D', 'h', 'Natural boobs')

        Returns the normalized category name (e.g., 'DD_cup', '32D_bra', 'H_metric_cup', 'Natural boobs')
        Raises ValueError if the category is invalid.
        """
        category = category.strip()
        orig_category = category  # Preserve original for error message

        # Check for bra size (e.g., '32D', '36DD')
        bra_size_match = re.match(r'^(\d{2,3})([A-Z]{1,3})$', category)
        if bra_size_match:
            band, cup = bra_size_match.groups()
            if band in self.VALID_BAND_SIZES and (
                cup.upper() in self.VALID_CUP_SIZES['single'] or
                cup.upper() in self.VALID_CUP_SIZES['double'] or
                cup.upper() in self.VALID_CUP_SIZES['triple']
            ):
                return f"{band}{cup.upper()}_bra"
            else:
                raise ValueError(f"Invalid bra size: {orig_category}. Band must be 26-60 (even), cup must be a valid single, double, or triple cup size.")

        # Check for cup size (e.g., 'DD', 'hh')
        cup = category.upper()
        if cup in self.VALID_CUP_SIZES['single'] or cup in self.VALID_CUP_SIZES['double'] or cup in self.VALID_CUP_SIZES['triple']:
            return f"{cup}_cup"

        # Check for metric cup size (e.g., 'h', 'K')
        if category.lower() in {c.lower() for c in self.VALID_CUP_SIZES['metric']}:
            return f"{category.upper()}_metric_cup"

        # Check for other valid categories (e.g., 'Natural boobs', 'Large areolas')
        if category in self.VALID_OTHER_CATEGORIES:
            return category

        raise ValueError(f"Invalid category: {orig_category}. Must be a valid bra size (e.g., '32D'), cup size (e.g., 'DD'), metric cup size (e.g., 'H'), or other category (e.g., 'Natural boobs').")

    @lru_cache(maxsize=100)
    def get_category_members(self, category: str) -> Set[str]:
        """
        Fetch all performer names from a given category by scraping category pages.

        Parameters:
        - category: The normalized category name (e.g., 'HH_cup', '32D_bra', 'Natural_boobs')

        Returns a set of performer names.
        """
        members: Set[str] = set()
        category = category.replace(' ', '_')  # Ensure underscores for URL
        url = f"{self.BASE_URL}/boobs/Category:{category}"
        params = {}

        while True:
            try:
                response = requests.get(
                    url,
                    params=params,
                    headers=self.headers,
                    proxies=self.proxies,
                    timeout=10
                )
                response.raise_for_status()
                soup = BeautifulSoup(response.text, 'html.parser')

                # Extract performer names from mw-pages
                mw_pages = soup.find('div', id='mw-pages')
                if mw_pages:
                    for li in mw_pages.find_all('li'):
                        a = li.find('a')
                        if a and a.get('title') and 'mw-redirect' not in a.get('class', []):
                            members.add(a['title'])

                # Check for pagination
                next_page = mw_pages.find('a', text=re.compile('next page', re.I)) if mw_pages else None
                if not next_page or not next_page.get('href'):
                    break

                # Construct next page URL
                next_url = self.BASE_URL + next_page['href']
                url, query = next_url.split('?') if '?' in next_url else (next_url, '')
                params = dict(param.split('=') for param in query.split('&') if '=' in param)
                params = {k: v.replace('+', ' ') for k, v in params.items()}  # Decode spaces

                time.sleep(self.delay)  # Respectful delay

            except requests.RequestException as e:
                print(f"Request error for category '{category}': {e}")
                break

        return members

    def get_performers(self, category: str) -> List[Dict]:
        """
        Get performers that belong to the specified category.

        Parameters:
        - category: User-provided category name (e.g., 'DD', '32D', 'Natural boobs')

        Returns sorted list of performer dictionaries with name and url.
        """
        if not category:
            return []

        # Normalize category
        try:
            normalized_category = self.normalize_category(category)
        except ValueError as e:
            raise ValueError(str(e))

        # Fetch members for the category
        performers = sorted(list(self.get_category_members(normalized_category)))
        return [{
            'name': name,
            'url': f"{self.BASE_URL}/boobs/{name.replace(' ', '_')}"
        } for name in performers]

    def get_performer_details(self, name: str) -> Dict:
        """
        Fetch and parse details from a specific performer's page.

        Parameters:
        - name: The performer's name (e.g., 'Maggie Bliss')

        Returns a dictionary with structured details.
        """
        url = f"{self.BASE_URL}/boobs/{name.replace(' ', '_')}"
        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            data: Dict = {}

            # Extract image
            infobox = soup.find('table', class_='infobox')
            if infobox:
                img = infobox.find('img')
                if img and 'src' in img.attrs:
                    data['image'] = self.BASE_URL + img['src'] if img['src'].startswith('/') else img['src']

            # Parse infobox
            if infobox:
                rows = infobox.find_all('tr')
                current_section = None
                for row in rows:
                    th = row.find('th')
                    if th and th.has_attr('colspan') and th.text.strip() in ['Personal', 'Body', 'Performances']:
                        current_section = th.text.strip().lower()
                        data[current_section] = {}
                        continue

                    cells = row.find_all('td')
                    if len(cells) == 2:
                        key = cells[0].text.strip().rstrip(':').lower().replace('\xa0', ' ').replace(' ', '_')
                        value = cells[1].text.strip()
                        value = re.sub(r'\[\d+\]', '', value).strip()  # Remove citations
                        value = re.sub(r'\s+', ' ', value)
                        if current_section:
                            data[current_section][key] = value
                        else:
                            data[key] = value

            # Extract bio
            bio = ''
            content = soup.find('div', id='mw-content-text')
            if content:
                for elem in content.find_all(['p'], recursive=False):
                    bio += elem.text.strip() + '\n'
                    if elem.next_sibling and elem.next_sibling.name == 'h2':
                        break
            if bio:
                data['bio'] = bio.strip()

            # Extract external links
            external_links = []
            h2 = content.find('h2', string=re.compile('External Links', re.I))
            if h2:
                ul = h2.find_next('ul')
                if ul:
                    for li in ul.find_all('li'):
                        a = li.find('a', class_='external')
                        if a:
                            external_links.append({
                                'text': li.text.strip(),
                                'url': a['href']
                            })
            if external_links:
                data['external_links'] = external_links

            time.sleep(self.delay)  # Respectful delay
            return data

        except requests.RequestException as e:
            print(f"Request error for performer '{name}': {e}")
            return {}