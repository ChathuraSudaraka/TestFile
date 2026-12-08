import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
from urllib.parse import urlencode
import re


class XvideosApi(object):
    def __init__(self, proxies: Union[dict, None] = None):
        self.BASE_URL = "https://www.xvideos.com"
        self.HEADERS = {
            "Content-Type": "text/html; charset=UTF-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 GLS/100.10.9939.100"
        }

        self.proxies = proxies

    def scrape_new(self, page_number: int = 0, sexual_orientation: str = '') -> List[Dict[str, str]]:

        if sexual_orientation in ["gay", "shemale"]:
            url = f"{self.BASE_URL}/{sexual_orientation}/{page_number}" if page_number > 0 else f"{self.BASE_URL}/{sexual_orientation}"
        else:
            url = f"{self.BASE_URL}/new/{page_number}" if page_number > 0 else self.BASE_URL

        response = requests.get(url, headers=self.HEADERS, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')
        videos = []

        for video_div in soup.find_all("div", class_="frame-block thumb-block"):
            try:
                # Extract thumbnail URL
                thumbnail_url = video_div.find("img").get("data-src", "").strip()
                
                # Extract video URL
                video_url = self.BASE_URL + video_div.find("a").get("href", "").strip()
                
                # Extract duration
                duration = video_div.find("span", class_="duration").text.strip()
                
                # Extract name
                name = video_div.find("p", class_="title").find("a").get("title", "").strip()
                
                # Extract views
                metadata = video_div.find("p", class_="metadata")
                views_text = metadata.text if metadata else ""
                views = (
                    views_text.split("Views")[0].split("-")[-1].strip()
                    if "Views" in views_text
                    else "N/A"
                )
                
                videos.append({
                    "thumbnail_url": thumbnail_url,
                    "video_url": video_url,
                    "embed_url": "https://www.xvideos.com/embedframe/"+video_url.split('video.')[1].split('/')[0],
                    "duration": duration,
                    "name": name,
                    "views": views
                })
            except Exception as e:
                continue

        return videos

    def scrape_search(self, search_query: str, params: dict = None) -> Dict[str, str]:
        query_params = {"k": search_query}
        
        if params:
            query_params.update(params)
        
        url = f"{self.BASE_URL}/?{urlencode(query_params)}"
        response = requests.get(url, headers=self.HEADERS, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        videos = []

        for video_div in soup.find_all("div", class_="frame-block thumb-block"):
            try:
                thumbnail_url = video_div.find("img").get("data-src", "").strip()
                video_url = self.BASE_URL + video_div.find("a").get("href", "").strip()
                duration = video_div.find("span", class_="duration").text.strip()
                name = video_div.find("p", class_="title").find("a").get("title", "").strip()

                metadata = video_div.find("p", class_="metadata")
                views_text = metadata.text if metadata else ""
                views = (
                    views_text.split("Views")[0].split("-")[-1].strip()
                    if "Views" in views_text
                    else "N/A"
                )
                
                videos.append({
                    "thumbnail_url": thumbnail_url,
                    "video_url": video_url,
                    "embed_url": "https://www.xvideos.com/embedframe/"+video_url.split('video.')[1].split('/')[0],
                    "duration": duration,
                    "name": name,
                    "views": views
                })
            except Exception as e:
                continue

        return videos

    def scrape_star_info(self, name: str) -> Dict[str, str]:
        name_url_dash = name.lower().replace(" ", "-")
        name_url_underscore = name.lower().replace(" ", "_")

        url_variations = [
            f"{self.BASE_URL}/pornstars/{name_url_dash}",  # /pornstars/ with dash
            f"{self.BASE_URL}/pornstars/{name_url_underscore}",  # /pornstars/ with underscore
            f"{self.BASE_URL}/pornstars/{name_url_dash}-model",  # /pornstars/ with -model suffix and dash
            f"{self.BASE_URL}/pornstars/{name_url_underscore}-model",  # /pornstars/ with -model suffix and underscore
            f"{self.BASE_URL}/pornstars/{name_url_dash}-1",  # /pornstars/ with -1 suffix and dash
            f"{self.BASE_URL}/pornstars/{name_url_underscore}-1",  # /pornstars/ with -1 suffix and underscore
            f"{self.BASE_URL}/{name_url_dash}",  # No /pornstars/ prefix with dash
            f"{self.BASE_URL}/{name_url_underscore}",  # No /pornstars/ prefix with underscore
            f"{self.BASE_URL}/{name_url_dash}-model",  # No /pornstars/ prefix with -model suffix and dash
            f"{self.BASE_URL}/{name_url_underscore}-model",  # No /pornstars/ prefix with -model suffix and underscore
            f"{self.BASE_URL}/{name_url_dash}-1",  # No /pornstars/ prefix with -1 suffix and dash
            f"{self.BASE_URL}/{name_url_underscore}-1"  # No /pornstars/ prefix with -1 suffix and underscore
        ]

        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36', **self.HEADERS}

        for url in url_variations:
            response = requests.get(url, headers=headers, proxies=self.proxies)
            soup = BeautifulSoup(response.text, 'html.parser')

            profile_title = soup.find('h4', class_='bg-title grey')
            if profile_title and name.lower() in profile_title.text.lower():
                return self.extract_star_info(soup)

        return {"error": f"No information found for {name}"}

    def extract_star_info(self, soup: BeautifulSoup) -> Dict[str, str]:
        try:

            info = {
                "name": soup.find('h4', class_='bg-title grey').text.strip(),
                "gender": soup.select_one("#pinfo-sex span").text.strip() if soup.select_one("#pinfo-sex span") else "N/A",
                "age": soup.select_one("#pinfo-age span").text.strip() if soup.select_one("#pinfo-age span") else "N/A",
                "country": soup.select_one("#pinfo-country span").text.strip() if soup.select_one("#pinfo-country span") else "N/A",
                "profile_hits": soup.select_one("#pinfo-profile-hits span").text.strip() if soup.select_one("#pinfo-profile-hits span") else "N/A",
                "total_video_views": soup.select_one("#pinfo-videos-views span").text.strip() if soup.select_one("#pinfo-videos-views span") else "N/A",
                "signed_up": soup.select_one("#pinfo-signedup span").text.strip() if soup.select_one("#pinfo-signedup span") else "N/A",
                "last_activity": soup.select_one("#pinfo-lastactivity span a").text.strip() if soup.select_one("#pinfo-lastactivity span a") else "N/A",
                "profile_image": soup.select_one(".profile-pic img").get("src", "").strip(),
                "videos": []
            }

            # Extract tags
            tags = soup.select_one("#pinfo-video-tags span small").text.strip() if soup.select_one("#pinfo-video-tags span small") else "N/A"
            new_tags = []
            for item in tags.strip().strip('"').split(","):
                match = re.match(r"\s*(.+?)\s*\((\d+)\)\s*", item)
                if match:
                    name = match.group(1).strip()
                    number = int(match.group(2))
                    new_tags.append({name: number})

            info['tags'] = new_tags

            # Extract 'worked for' section
            worked_for_section = soup.find('p', {'id': 'pinfo-workedfor'})
            if worked_for_section:
                info['worked_for'] = [a.text.strip() for a in worked_for_section.find_all('a')]

            # Extract video information
            video_blocks = soup.select(".mozaique .frame-block.thumb-block")
            for video in video_blocks:
                title = video.select_one(".thumb-under .title a").get("title", "").strip()
                video_url = self.BASE_URL + video.select_one(".thumb-under .title a").get("href", "").strip()
                duration = video.select_one(".thumb-under .metadata .duration").text.strip()
                views = video.select_one(".thumb-under .metadata").text.split('-')[-1].strip() if video.select_one(".thumb-under .metadata") else "N/A"

                info["videos"].append({
                    "title": title,
                    "video_url": video_url,
                    "duration": duration,
                    "views": views
                })

            return info
        except Exception as e:
            return {"error": f"Error extracting information: {str(e)}"}

    def scrape_categories(self, sexual_orientation: str = '') -> List[str]:
        if sexual_orientation in ["gay", "shemale"]:
            url = f"{self.BASE_URL}/{sexual_orientation}"
        else:
            url = self.BASE_URL

        response = requests.get(url, headers=self.HEADERS, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')

        categories = []
        menu = soup.find("ul", class_="head__menu-line__main-menu")

        if menu:
            sub_list = menu.find_all("li", class_="with-sub-list")
            for item in sub_list:
                sub_menu = item.find("ul", class_="sub-list")
                if sub_menu:
                    links = sub_menu.find_all("li")
                    for link in links:
                        category_name = link.get_text(strip=True)
                        categories.append(category_name)
        
        return categories


    def scrape_pornstars_index(self, page_number: int = 0) -> List[Dict[str, str]]:
        url = f"{self.BASE_URL}/pornstars-index/{page_number}" if page_number > 0 else f"{self.BASE_URL}/pornstars-index"
        response = requests.get(url, headers=self.HEADERS, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')
        pornstars = []

        for div in soup.find_all("div", class_="thumb-block thumb-block-profile"):
            try:
                rank_text = div.find("p", class_="profile-name").find("strong").text.strip()
                rank = rank_text[1:]
                name = div.find("p", class_="profile-name").find("a").text.strip()
                video_count = div.find("p", class_="profile-counts") .find("span", class_="with-sub").text.strip()
                pornstars.append({
                    "rank": rank,
                    "name": name,
                    "video_count": video_count
                })
            except Exception as e:
                continue

        return pornstars
