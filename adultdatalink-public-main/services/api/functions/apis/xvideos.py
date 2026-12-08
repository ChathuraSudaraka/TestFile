import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
from urllib.parse import urlencode
import re
import json


class XvideosApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.xvideos.com"
        self.headers = headers
        self.proxies = proxies

    def scrape_new(self, page_number: int = 0, sexual_orientation: str = '') -> List[Dict[str, str]]:

        if sexual_orientation in ["gay", "shemale"]:
            url = f"{self.BASE_URL}/{sexual_orientation}/{page_number}" if page_number > 0 else f"{self.BASE_URL}/{sexual_orientation}"
        else:
            url = f"{self.BASE_URL}/new/{page_number}" if page_number > 0 else self.BASE_URL

        response = requests.get(url, headers=self.headers, proxies=self.proxies)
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

    def scrape_search(self, search_query: str, params: dict = None) -> Dict[str, str]:
        query_params = {"k": search_query}
        
        if params:
            query_params.update(params)
        
        url = f"{self.BASE_URL}/?{urlencode(query_params)}"
        response = requests.get(url, headers=self.headers, proxies=self.proxies)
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

    def scrape_star_info(self, model_name: str) -> Dict[str, str]:
        search_query = model_name.replace(" ", "+")
        initial_page_url = f"{self.BASE_URL}/?k={search_query}"

        try:
            response = requests.get(initial_page_url, headers=self.headers, proxies=self.proxies, timeout=10)
        except requests.RequestException as e:
            return {'api_error': str(e), 'code': 500}

        if response.status_code != 200:
            return {'api_error': 'failed to request porstar url', 'code': response.status_code, 'url': initial_page_url}

        soup = BeautifulSoup(response.text, 'html.parser')
        model_name_lower = model_name.lower().replace(" ", "-")
        profile_link = soup.find('a', href=lambda href: href and 
                            (href.startswith("/pornstars") or href.startswith("/models")) and 
                            model_name_lower.replace("-", "").replace(" ", "") in href.lower().replace("-", "").replace(" ", ""))


        if not profile_link or 'href' not in profile_link.attrs:
            return {'message': 'No profile URL found', 'code': 404}

        profile_url = f"{self.BASE_URL}{profile_link['href']}"
        profile_response = requests.get(profile_url, headers=self.headers, proxies=self.proxies)

        if profile_response.status_code == 200:
            profile_soup = BeautifulSoup(profile_response.text, 'html.parser')
            return self.extract_star_info(profile_soup)

        else:
            return {'api_error': 'failed to extract model information', 'status_code': profile_response.status_code}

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

        response = requests.get(url, headers=self.headers, proxies=self.proxies)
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
        response = requests.get(url, headers=self.headers, proxies=self.proxies)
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

    def scrape_video_information(self, video_url: str = '') -> Dict[str, Union[str, dict, list]]:
        response = requests.get(video_url, headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')
        video_info = {}
        
        # Extract title
        title_elem = soup.find('h2', class_='page-title')
        video_info['title'] = title_elem.text.strip() if title_elem else 'N/A'
        
        # Extract duration
        duration_elem = title_elem.find('span', class_='duration') if title_elem else None
        video_info['duration'] = duration_elem.text.strip() if duration_elem else 'N/A'
        
        # Extract quality
        quality_elem = title_elem.find('span', class_='video-hd-mark') if title_elem else None
        video_info['quality'] = quality_elem.text.strip() if quality_elem else 'N/A'
        
        # Extract uploader information
        uploader_elem = soup.find('li', class_='main-uploader')
        if uploader_elem:
            uploader = {
                'name': uploader_elem.find('span', class_='name').text.strip(),
                'url': self.BASE_URL + uploader_elem.find('a')['href'],
                'subscribers': uploader_elem.find('span', class_='count').text.strip()
            }
        else:
            uploader = {'name': 'N/A', 'url': 'N/A', 'subscribers': 'N/A'}
        video_info['uploader'] = uploader
        
        # Extract model information
        model_elem = soup.find('li', class_='model')
        if model_elem:
            model = {
                'name': model_elem.find('span', class_='name').text.strip(),
                'subscribers': model_elem.find('span', class_='count').text.strip()
            }
        else:
            model = {'name': 'N/A', 'subscribers': 'N/A'}
        video_info['model'] = model
        
        # Extract tags
        tags = []
        for tag_elem in soup.find_all('a', class_='is-keyword'):
            tags.append(tag_elem.text.strip())
        video_info['tags'] = tags
        
        # Extract views
        video_info['views'] = soup.find('div', id='v-views').find('strong').text.strip() if soup.find('div', id='v-views') else 'N/A'
        
        # Extract likes and dislikes
        likes_elem = soup.find('span', class_='rating-good-nbr')
        dislikes_elem = soup.find('span', class_='rating-bad-nbr')
        video_info['like_count'] = likes_elem.text.strip() if likes_elem else 'N/A'
        video_info['dislike_count'] = dislikes_elem.text.strip() if dislikes_elem else 'N/A'
        
        # Extract percentages
        like_perc_elem = soup.find('span', class_='rating-good-perc')
        dislike_perc_elem = soup.find('span', class_='rating-bad-perc')
        video_info['like_percentage'] = like_perc_elem.text.strip() if like_perc_elem else 'N/A'
        video_info['dislike_percentage'] = dislike_perc_elem.text.strip() if dislike_perc_elem else 'N/A'
        
        # Extract video URLs and thumbnail URL from script tags
        high_url = None
        low_url = None
        thumbnail_url = None
        for script in soup.find_all('script'):
            if script.string:
                content = script.string
                high_match = re.search(r'setVideoUrlHigh\s*\(\s*[\'"](https?://.*?\.mp4[^\'"]*)[\'"]\s*\)', content)
                low_match = re.search(r'setVideoUrlLow\s*\(\s*[\'"](https?://.*?\.mp4[^\'"]*)[\'"]\s*\)', content)
                thumb_match = re.search(r'setThumbUrl169\s*\(\s*[\'"](https?://.*?\.jpg[^\'"]*)[\'"]\s*\)', content)
                if high_match:
                    high_url = high_match.group(1)
                if low_match:
                    low_url = low_match.group(1)
                if thumb_match:
                    thumbnail_url = thumb_match.group(1)
                if high_url and low_url and thumbnail_url:
                    break
        video_info['hd_url'] = high_url if high_url else 'N/A'
        video_info['sd_url'] = low_url if low_url else 'N/A'
        video_info['thumbnail_url'] = thumbnail_url if thumbnail_url else 'N/A'
        video_info['embed_url'] = f"https://www.xvideos.com/embedframe/{video_url.split('/')[3].split('.')[1]}"
        
        # Extract related videos from video_related JSON
        related_videos = []
        for script in soup.find_all('script'):
            if script.string and 'video_related' in script.string:
                try:
                    # Extract JSON from video_related variable
                    json_match = re.search(r'var video_related=\[(.*?)\];', script.string, re.DOTALL)
                    if json_match:
                        related_data = json.loads(f'[{json_match.group(1)}]')
                        for video in related_data:
                            related_videos.append({
                                'title': video.get('tf', 'N/A'),
                                'views': video.get('n', 'N/A'),
                                'duration': video.get('d', 'N/A'),
                                'thumbnail_url': video.get('i', 'N/A'),
                                'video_url': self.BASE_URL + video.get('u', '')
                            })
                except (json.JSONDecodeError, AttributeError):
                    continue
                break
        video_info['related_videos'] = related_videos
        
        return video_info