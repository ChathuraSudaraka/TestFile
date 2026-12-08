import re
import requests
from bs4 import BeautifulSoup
from typing import Union, Dict
from urllib.parse import quote
import time

from typing import List, Dict, Union

class SexStoriesApi(object):
    def __init__(self, **kwargs):
        self.BASE_URL = "https://www.sexstories.com"
        self.headers = kwargs['headers']
        self.proxies = kwargs['proxies']
        self.THEMES = kwargs['themes']
        self.GENRES = kwargs['genres']


    def scrape_home(self):
        try:
            response = requests.get(self.BASE_URL, headers=self.headers, proxies=self.proxies, verify=False)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve data, status code: {response.status_code}'}

            html_content = response.text
            soup = BeautifulSoup(html_content, 'html.parser')
            sections = soup.find_all('h3', class_='notice')

            stories = []

            for section in sections:
                section_title = section.get_text(strip=True) if section else "Unknown Section"
                ul_tag = section.find_next('ul', class_='stories_list') if section else None

                if ul_tag:
                    list_items = ul_tag.find_all('li')
                    for item in list_items:
                        story = {
                            'title': (item.find('a').get_text(strip=True) if item.find('a') else "Unknown Title"),
                            'story_url': (self.BASE_URL + item.find('a').get('href') if item.find('a') else None),
                            'author': (item.find('a', href=re.compile('^/profile')).get_text(strip=True) if item.find('a', href=re.compile('^/profile')) else "Unknown Author"),
                            'summary': (item.find('p').get_text(strip=True).replace('«', '').replace('»', '') if item.find('p') else "No Summary"),
                            'rating': (round(float(item.find('strong').get_text(strip=True).replace('%', '')) / 100, 2) if item.find('strong') else "No Rating"),
                            'views': (int(item.find_all('strong')[1].get_text(strip=True)) if len(item.find_all('strong')) > 1 else "No Views"),
                            'posted': (item.find('strong', text=re.compile(r'\d{1,2} [a-zA-Z]+ \d{4}')).get_text(strip=True) if item.find('strong', text=re.compile(r'\d{1,2} [a-zA-Z]+ \d{4}')) else "Unknown Date"),
                            'section': section_title
                        }

                        if story['title'] != 'More...':
                            stories.append(story)

            return {'stories': stories}

        except Exception as e:
            return {'error': str(e)}

    def scrape_updates(self, page_number=None):
        try:
            if page_number:
                url = f"{self.BASE_URL}/{page_number}"
            else:
                url = self.BASE_URL

            response = requests.get(url, headers=self.headers, proxies=self.proxies, verify=False)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve data, status code: {response.status_code}'}

            html_content = response.text
            soup = BeautifulSoup(html_content, 'html.parser')

            stories = []
            ul_tag = soup.find('ul', class_='stories_list')
            if ul_tag:
                list_items = ul_tag.find_all('li')
                for item in list_items:
                    story = {
                        'title': (item.find('a').get_text(strip=True) if item.find('a') else "Unknown Title"),
                        'story_url': (self.BASE_URL + item.find('a').get('href') if item.find('a') else None),
                        'author': (item.find('a', href=re.compile('^/profile')).get_text(strip=True) if item.find('a', href=re.compile('^/profile')) else "Unknown Author"),
                        'summary': (item.find('p').get_text(strip=True).replace('«', '').replace('»', '') if item.find('p') else "No Summary"),
                        'rating': (round(float(item.find('strong').get_text(strip=True).replace('%', '')) / 100, 2) if item.find('strong') else "No Rating"),
                        'views': (int(item.find_all('strong')[1].get_text(strip=True)) if len(item.find_all('strong')) > 1 else "No Views"),
                        'posted': (item.find('strong', text=re.compile(r'\d{1,2} [a-zA-Z]+ \d{4}')).get_text(strip=True) if item.find('strong', text=re.compile(r'\d{1,2} [a-zA-Z]+ \d{4}')) else "Unknown Date"),
                    }

                    if story['title'] != 'More...':
                        stories.append(story)

            return {'stories': stories}

        except Exception as e:
            return {'error': str(e)}

    def scrape_themes(self):
        """
        Extract themes from the themes.html content.
        
        Args:
            html_content (str): The HTML content of themes.html.
        
        Returns:
            list[dict]: A list of themes with their details.
        """

        response = requests.get(self.BASE_URL, headers=self.headers, proxies=self.proxies, verify=False)
        if response.status_code != 200:
            return {'error': f'Failed to retrieve data, status code: {response.status_code}'}

        html_content = response.text
        soup = BeautifulSoup(html_content, 'html.parser')
        themes_list = []

        themes_section = soup.find("h2", string="Themes")
        if not themes_section:
            return themes_list
        
        ul = themes_section.find_next("ul")
        if not ul:
            return themes_list

        for li in ul.find_all("li"):
            link = li.find("a")
            if not link:
                continue

            theme_name = link.text.strip()
            theme_url = link.get("href").strip()
            story_count = None
            
            # Extract story count from the remaining text in <li>
            if "(" in li.text and ")" in li.text:
                count_text = li.text.split("(", 1)[1].split(")", 1)[0].strip()
                try:
                    story_count = int(count_text.replace(",", ""))
                except ValueError:
                    pass

            themes_list.append({
                "name": theme_name,
                "url": theme_url,
                "story_count": story_count,
            })

        return {'themes': themes_list}

    def scrape_genres(self):
        """
        Extract genres.

        Returns:
            List[Dict[str, Union[str, int]]]: A list of genres with their details.
        """

        response = requests.get(self.BASE_URL, headers=self.headers, proxies=self.proxies, verify=False)
        if response.status_code != 200:
            return {'error': f'Failed to retrieve data, status code: {response.status_code}'}

        html_content = response.text
        soup = BeautifulSoup(html_content, "html.parser")
        genres_list = []

        # Locate the Genres section
        genres_section = soup.find("h2", string="Genres")
        if not genres_section:
            return genres_list

        ul = genres_section.find_next("ul")
        if not ul:
            return genres_list

        # Iterate over the list items to extract genre details
        for li in ul.find_all("li"):
            link = li.find("a")
            if not link:
                continue

            genre_name = link.text.strip()
            genre_url = link.get("href").strip()
            story_count = None

            # Extract story count
            if "(" in li.text and ")" in li.text:
                count_text = li.text.split("(", 1)[1].split(")", 1)[0].strip()
                try:
                    story_count = int(count_text.replace(",", ""))
                except ValueError:
                    pass

            genres_list.append({
                "name": genre_name,
                "url": genre_url,
                "story_count": story_count,
            })

        return {'genres': genres_list}

    def scrape_authors(self, filter_: str, page: int = 1):
        url = f'{self.BASE_URL}/authors/{page}/{filter_}'

        try:
            response = requests.get(url, headers=self.headers, proxies=self.proxies, verify=False)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve data, status code: {response.status_code}'}

            html_content = response.text
            soup = BeautifulSoup(html_content, 'html.parser')
            data = []

            ul_tag = soup.find('ul', class_='stories_list')
            if ul_tag:
                list_items = ul_tag.find_all('li')
                for item in list_items:
                    profile_link = item.find('a')['href']
                    profile_name = item.find('a').text.strip()
                    number_of_stories = item.find_all('strong')[0].text.strip()
                    last_post_time = item.find_all('strong')[1].text.strip()
                    average_rating = item.find_all('strong')[2].text.strip()
                    
                    data.append({
                        'profile_link': profile_link,
                        'profile_name': profile_name,
                        'number_of_stories': number_of_stories,
                        'last_post_time': last_post_time,
                        'average_rating': average_rating
                    })
                
            return {'authors': data}
        
        except Exception as e:
            return {'error': str(e)}

    def scrape_story(self, story_url: str):
        try:
            if self.BASE_URL in story_url:
                full_url = story_url
            else:
                full_url = self.BASE_URL + story_url

            response = requests.get(full_url, headers=self.headers, proxies=self.proxies, verify=False)
            if response.status_code != 200:
                return {'error': f'Failed to retrieve data, status code: {response.status_code}'}

            html_content = response.content
            soup = BeautifulSoup(html_content, 'html.parser')
 
            story_info_div = soup.find('div', class_='story_info')
            title_tag = story_info_div.find('h2')
            if title_tag:
                title_span = title_tag.find('span', class_='title_link')
                if title_span:
                    author_tag = title_span.find('a', href=True)
                    author_name = author_tag.text.strip() if author_tag else None
                    author_url = author_tag['href'] if author_tag else None
                    title_span.decompose()
                else:
                    author_name = None
                    author_url = None

                title = title_tag.text.strip() if title_tag else None
            else:
                title = None

    
            genre_tag = soup.find_all('div', class_='top_info')[0] if len(soup.find_all('div', class_='top_info')) > 0 else None
            genre = genre_tag.text.strip() if genre_tag else None

            author_info_tag = soup.find_all('div', class_='top_info')[1] if len(soup.find_all('div', class_='top_info')) > 1 else None
            if author_info_tag:
                h3_tag = author_info_tag.find('h3')
                if h3_tag:
                    h3_tag.decompose()
                author_info_text = author_info_tag.text.strip().replace('\xa0', ' ').replace('\n', ' ').strip()

                author_info = {}
                info_parts = author_info_text.split('  ')
                for part in info_parts:
                    if 'Gender' in part:
                        author_info['gender'] = part.split(':')[-1].strip()
                    elif 'Age' in part:
                        author_info['age'] = part.split(':')[-1].strip()
                    elif 'Location' in part:
                        author_info['location'] = part.split(':')[-1].strip()
            else:
                author_info = None


            date_tag = soup.find('div', class_='story_date')
            if date_tag:
                date_text = date_tag.text.strip()
                date = date_text.split('Report')[0].strip() 
            else:
                date = None

            story_bottom_info = soup.find_all('div', class_='story_info')[1]
            if story_bottom_info:
                read_count = story_bottom_info.find('span', class_='color2')
                read_count = read_count.text.strip() if read_count else None

                rating = story_bottom_info.find_all('span', class_='color2')[1] if len(story_bottom_info.find_all('span', class_='color2')) > 1 else None
                rating = rating.text.strip() if rating else None

                votes_count = story_bottom_info.find('a', class_='color2')
                votes_count = votes_count.text.strip().split(' ')[0] if votes_count else None
                
            else:
                read_count = None
                rating = None
                votes_count = None

            block_panels = soup.find_all('div', class_='block_panel')

           
            introduction = block_panels[0].h2.decompose() if block_panels[0].h2 else None

            story_text = block_panels[1].prettify()
            votes_comment_index = story_text.find("<!-- VOTES -->")
            if votes_comment_index != -1:
                story_text = story_text[:votes_comment_index].strip()

            story_soup = BeautifulSoup(story_text, 'html.parser')
            for block_tag in story_soup.find_all(['div', 'p', 'br']):
                block_tag.insert_before('\n')
                block_tag.unwrap()

            final_story_text = story_soup.get_text(strip=False)

            story_data = {
                'title': title,
                'author': {
                    'name': author_name,
                    'url': author_url
                },
                'info': {
                    'genre': genre,
                    'author_info': author_info
                },
                'date': date,
                'introduction': block_panels[0].text.strip(),
                'story_info': {
                    'read_count': read_count,
                    'rating': rating,
                    'votes_count': votes_count
                },
                'story': final_story_text
            }

            return story_data

        except Exception as e:
            return {'error': str(e)}
            
    def search(
        self,
        page: int = 1,
        sort: str = "relevance",
        keywords: str = "",
        category: str = "",
        genre: str = "",
        date_begin: str = "",
        date_end: str = "",
        type: str = "stories"
    ):
        """
        Perform a search using a GET request to the /search/ endpoint and extract story details.

        Parameters:
        - page: Page number (starts at 1).
        - sort: Sort order ('relevance', 'name', 'rate', 'view', 'date').
        - keywords: Search keywords.
        - category: Category ID (e.g., '2' for Anal).
        - genre: Genre ID (e.g., '9' for Fantasy).
        - date_begin: Start date in YYYY-MM-DD format.
        - date_end: End date in YYYY-MM-DD format.
        - type: Type of content (default: 'stories').

        Returns:
        - dict with extracted stories and metadata, or error details.
        """
        # Validate sort
        valid_sorts = ["relevance", "name", "rate", "view", "date"]
        if sort not in valid_sorts:
            return {"error": f"Invalid sort. Must be one of: {', '.join(valid_sorts)}"}

        # Validate category and genre
        if category and category not in self.THEMES:
            return {"error": f"Invalid category ID: {category}", "valid_categories": self.THEMES}
        if genre and genre not in self.GENRES:
            return {"error": f"Invalid genre ID: {genre}", "valid_genres": self.GENRES}

        # Construct URL
        url_parts = [f"{self.BASE_URL}/search", str(page), sort]
        keywords = keywords.strip() or "all"
        url_parts.append(quote(keywords))
        url_parts.append(category if category else "")
        url_parts.append(genre if genre else "")
        url_parts.append(date_begin if date_begin else "")
        url_parts.append(date_end if date_end else "")
        search_url = "/".join(part for part in url_parts if part).rstrip("/")

        # Prepare metadata
        metadata = {
            "page": page,
            "sort": sort,
            "keywords": keywords if keywords != "all" else "",
            "category_id": category,
            "category_name": self.THEMES.get(category, "") if category else "",
            "genre_id": genre,
            "genre_name": self.GENRES.get(genre, "") if genre else "",
            "date_begin": date_begin,
            "date_end": date_end,
            "type": type,
            "search_url": search_url
        }

        try:
            response = requests.get(search_url, headers=self.headers, proxies=self.proxies, timeout=10, verify=False)
            response.raise_for_status()

            # Parse HTML response
            soup = BeautifulSoup(response.text, 'html.parser')
            ul_tag = soup.find('ul', class_='stories_list')
            stories = []

            if ul_tag:
                for li in ul_tag.find_all('li'):
                    # Extract title and story URL
                    title_tag = li.find('h4').find('a') if li.find('h4') else None
                    title = title_tag.get_text(strip=True) if title_tag else "Unknown Title"
                    story_url = title_tag['href'] if title_tag else None

                    # Extract author
                    author_tag = li.find('a', href=re.compile(r'^/profile'))
                    author = author_tag.get_text(strip=True) if author_tag else "Unknown Author"
                    author_url = author_tag['href'] if author_tag else None

                    # Extract summary
                    summary_tag = li.find('p')
                    summary = summary_tag.get_text(strip=True) if summary_tag else "No Summary"

                    # Extract rating, views, and posted date
                    strong_tags = li.find_all('strong')
                    rating = strong_tags[0].get_text(strip=True) if len(strong_tags) > 0 else "No Rating"
                    views = strong_tags[1].get_text(strip=True) if len(strong_tags) > 1 else "No Views"
                    posted = strong_tags[2].get_text(strip=True) if len(strong_tags) > 2 else "Unknown Date"

                    # Extract genre and themes
                    tags_text = li.get_text(strip=True)
                    tags_start = tags_text.find(posted) + len(posted)
                    tags = tags_text[tags_start:].split(',') if tags_start < len(tags_text) else []
                    tags = [tag.strip() for tag in tags if tag.strip()]
                    story_genre = tags[0] if tags else "Unknown Genre"
                    story_themes = tags[1:] if len(tags) > 1 else []

                    stories.append({
                        "title": title,
                        "story_url": story_url,
                        "author": {
                            "name": author,
                            "url": author_url
                        },
                        "summary": summary,
                        "rating": rating,
                        "views": views,
                        "posted": posted,
                        "genre": story_genre,
                        "themes": story_themes
                    })

            return {
                "metadata": metadata,
                "stories": stories
            }

        except requests.exceptions.RequestException as exc:
            return {"error": str(exc), "metadata": metadata}