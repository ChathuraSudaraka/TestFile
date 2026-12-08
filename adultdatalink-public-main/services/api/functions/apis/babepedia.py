import re
import requests
from bs4 import BeautifulSoup
from typing import Union, Dict
from urllib.parse import urljoin


class BabepediaApi(object):
    def __init__(self, proxies: Union[dict, None] = None):
        self.BASE_URL = "https://www.babepedia.com"
        self.HEADERS = {
            "Content-Type": "text/html; charset=UTF-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 GLS/100.10.9939.100"
        }

        self.proxies = proxies

    def parse_url(self, base_path: str, page_number: Union[int, None] = None) -> str:
        """
        Constructs the full URL based on a base path and optional page number, handling slashes correctly.
        
        Args:
            base_path (str): The base path (e.g., 'asianpornstartop100' or '/asianpornstartop100').
            page_number (Union[int, None]): Optional page number for pagination.
        
        Returns:
            str: The fully constructed URL.
        """
        # Strip leading and trailing slashes from base_path to normalize it
        cleaned_path = base_path.strip('/')
        full_url = urljoin(self.BASE_URL + '/', cleaned_path)
        
        if page_number:
            full_url += f"?page={page_number}"

        return full_url

    def extract_top_100_data(self, parsed_url: str) -> dict:
        """
        Extracts model data from the HTML content and formats it into JSON.

        Args:
            html_content (str): The HTML content of the page.

        Returns:
            dict: A dictionary containing the extracted model data in JSON format.
        """
        
        # Fetch the page
        response = requests.get(parsed_url, headers=self.HEADERS, proxies=self.proxies)
        
        if response.status_code == 200:
            # Use extract_top_100_data to process the HTML

            soup = BeautifulSoup(response.text, 'html.parser')
            data = {'models': []}

            # Loop through each thumbshot in the thumbs block
            for thumb in soup.select("div#thumbs span.thumbshot"):
                # Extract profile link and name
                profile_tag = thumb.find("a")
                profile_url = profile_tag.get("href") if profile_tag else None
                name_from_link = profile_tag.get("alt") if profile_tag else None  # Fallback from img alt

                # Extract thumbnail image URL
                img_tag = thumb.find("img", class_="thumbimg")
                image_src = self.BASE_URL + (img_tag.get("src") or "") if img_tag else None

                # Extract ranking and name from thumbtext
                thumbtext = thumb.find("div", class_="thumbtext")
                ranking = None
                name = None
                if thumbtext:
                    text_content = thumbtext.get_text(strip=True)
                    match = re.match(r"#(\d+):(.+)", text_content)
                    if match:
                        ranking = match.group(1)
                        name = match.group(2).strip()
                    else:
                        name = name_from_link  # Fallback to alt if no match

                # Append to the models list
                if name:  # Only add if we have a name
                    data['models'].append({
                        "ranking": ranking,
                        "name": name,
                        "profile_url": self.BASE_URL + profile_url if profile_url else None,
                        "image_src": image_src
                    })

            return data
        else:
            return {'api_error': response.text, 'code': response.status_code}
            

    def scrape_model_bio(self, model_name: Union[str, None] = None):
        full_url = f"{self.BASE_URL}/babe/{model_name}"
        response = requests.get(full_url, headers=self.HEADERS, proxies=self.proxies)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extracting the relevant information
            model_bio = {}
            
            model_bio['name'] = soup.find(id='babename').text.strip()

            thumbnail_div = soup.find(id='profimg')
            if thumbnail_div:
                thumbnail_img = thumbnail_div.find('img')
                model_bio['thumbnail'] = f"{self.BASE_URL}{thumbnail_img['src']}" if thumbnail_img else None

            aka = soup.find(id='aka')
            if aka:
                model_bio['also_known_as'] = [item.strip() for item in aka.text.strip().split('/')]

            aliases = []
            for alias_box in soup.find_all('div', class_='aliasbox'):
                alias_name = alias_box.find('span', class_='aliasname')
                alias_site = alias_box.find('span', class_='aliassite')
                if alias_name:
                    alias_text = alias_name.text.strip()
                    site_text = alias_site.text.strip() if alias_site else None
                    aliases.append({'alias': alias_text, 'site': site_text})

            model_bio['aliases'] = aliases


            rating_div = soup.find(id='tn15rating')
            if rating_div:
                rating_info = rating_div.find('div', class_='general rating')
                if rating_info:
                    rating_value = rating_info.find('b').text.strip() if rating_info.find('b') else None
                    small_tags = rating_info.find_all('small')
                    votes = small_tags[1].text.strip() if len(small_tags) > 1 else None
                    model_bio['rating'] = {
                        'value': rating_value,
                        'votes': votes
                    }


   
            # Extracting Ranking and Favorite Information
            rating_stats = soup.find('div', class_='ratingstats')
            if rating_stats:
                rank_info = rating_stats.find('small', class_='label')
                if rank_info:
                    rank = rank_info.text.strip().split('Current rank: #')[1].split(' ')[0] if 'Current rank' in rank_info.text else None
                    favorites = rank_info.text.strip().split('have favorited her')[0].split()[-1] if 'have favorited her' in rank_info.text else None
                    model_bio['ranking'] = {
                        'rank': rank,
                        'favorites': favorites
                    }


            # Extracting Bio Information
            bio_info = {}
            biolist = soup.find('ul', id='biolist')
            if biolist:
                for li in biolist.find_all('li'):
                    label = li.find('span', class_='label')
                    if label:
                        label_text = label.text.strip().lower()
                        value = li.text.replace(label.text, '').strip()
                        bio_info[label_text] = value
            model_bio['bio'] = bio_info


            # Extracting Social Links
            social_icons = soup.find(id='socialicons')
            if social_icons:
                social_links = {}
                for icon in social_icons.find_all('a', href=True):
                    platform_classes = icon.get('class', [])
                    if len(platform_classes) > 1:
                        platform = platform_classes[1]
                        social_links[platform] = icon['href']
                model_bio['social_links'] = social_links


            # Extracting About Bio Information
            about_section = soup.find('div', class_='babebanner separate')
            if about_section:
                model_bio['about'] = about_section.find('p').text.strip()


            galleries = []
            separate_divs = soup.find_all('div', class_='separate')
            for separate_div in separate_divs:
                gallery_section = separate_div.find('div', class_='thumbsblock')
                if gallery_section:
                    gallery_items = gallery_section.find_all('div', class_='thumbshot')
                    for item in gallery_items:
                        gallery_info = {}
                        link = item.find('a', href=True)
                        if link:
                            gallery_info['url'] = f"{self.BASE_URL}{link['href']}"
                        image = item.find('img', class_='thumbimg')
                        if image:
                            gallery_info['image'] = f"{self.BASE_URL}{image['data-src']}"
                        thumbtext = item.find('span', class_='thumbtext')
                        if thumbtext:
                            gallery_info['description'] = thumbtext.text.strip()
                        galleries.append(gallery_info)

            model_bio['galleries_and_photos'] = galleries


            # Extracting External Links Information
            external_links = []
            links_table = soup.find('div', class_='linkstable')
            if links_table:
                rows = links_table.find_all('tr')
                for row in rows:
                    link_info = {}

                    # Check if the first column exists and find the logo
                    first_col = row.find('td', class_='firstcol')
                    if first_col:
                        logo = first_col.find('img')
                        if logo:
                            link_info['logo'] = f"{self.BASE_URL}{logo['data-src']}"

                    # Check if the second column exists and find the link
                    second_col = row.find('td', class_='secondcol')
                    if second_col:
                        link = second_col.find('a', href=True)
                        if link:
                            link_info['url'] = link['href']
                            link_info['text'] = link.text.strip()

                    # Check if the fourth column exists and get the publication date
                    fourth_col = row.find('td', class_='fourthcol')
                    if fourth_col:
                        link_info['publication_date'] = fourth_col.text.strip()

                    # Check if the fifth column exists and find the report link
                    fifth_col = row.find('td', class_='fifthcol')
                    if fifth_col:
                        report_link = fifth_col.find('span', class_='reportlink')
                        if report_link:
                            link_info['report_link'] = report_link['id']

                    # Add the link information to the list if any data was found
                    if link_info:
                        external_links.append(link_info)

            model_bio['external_links'] = external_links


            comments = []
            comment_divs = soup.find_all('p', class_='commentbox')
            for comment_div in comment_divs:
                comment_text = comment_div.find('span', class_='comment').text.strip()
                comment_author = comment_div.find('span', class_='commentauthor')
                comment_date = comment_div.find('span', class_='commentdate')
                if comment_author:
                    author_name = comment_author.find('b').text.strip() if comment_author.find('b') else None
                    comments.append({
                        'comment': comment_text,
                        'author': author_name,
                        'datetime': comment_date.text.strip().replace('  🛈  ⚠', '')
                    })
            
            model_bio['comments'] = comments
            return model_bio

        else:
            return {'api_error': response, 'code': response.status_code}

    def scrape_home(self): # Needs to be refined to work better.
        response = requests.get(self.BASE_URL, headers=self.HEADERS, proxies=self.proxies)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Prepare the data dictionary
            data = {
                'latest-galleries': [],
                'babes-in-spotlight': [],
                'top-100': [],
                'birthdays': []
            }

            # Extract 'latest-galleries'
            for thumb in soup.select(".thumbshot a"):
                gallery_url = thumb["href"]
                img_tag = thumb.find("img")
                
                if img_tag:
                    img_title = img_tag.get("alt", "")
                    img_src = img_tag.get("src") or img_tag.get("data-src", "")
                    img_src = self.BASE_URL+img_src
                else:
                    img_title = ""
                    img_src = ""
                
                thumb_text_tag = thumb.find("span", class_="thumbtext")
                thumb_text = thumb_text_tag.text if thumb_text_tag else ""
                
                data['latest-galleries'].append({
                    "gallery_url": gallery_url,
                    "image_title": img_title,
                    "image_src": img_src,
                    "thumb_text": thumb_text
                })
            
            # Extract 'babes-in-spotlight'
            for babe in soup.select(".thumbshot.thumbshotlarge"):
                babe_url = babe.find("a")["href"]
                img_tag = babe.find("img")
                img_src = img_tag.get("data-src", "")
                img_alt = img_tag.get("alt", "")
                
                thumb_text_tag = babe.find("span", class_="thumbtext")
                thumb_text = thumb_text_tag.text if thumb_text_tag else ""
                
                data['babes-in-spotlight'].append({
                    "babe_url": babe_url,
                    "image_title": img_alt,
                    "image_src": img_src,
                    "thumb_text": thumb_text
                })

            # Extract 'tiktok-top-100'
            for tiktok_babe in soup.select("#thumbs3 .thumbshot"):
                tiktok_url = tiktok_babe.find("a")["href"]
                img_tag = tiktok_babe.find("img")
                img_src = img_tag.get("data-src", "")
                img_alt = img_tag.get("alt", "")
                
                thumb_text_tag = tiktok_babe.find("span", class_="thumbtext")
                thumb_text = thumb_text_tag.text if thumb_text_tag else ""
                
                data['top-100'].append({
                    "babe_url": tiktok_url,
                    "image_title": img_alt,
                    "image_src": img_src,
                    "thumb_text": thumb_text
                })

            for birthday_babe in soup.select("#thumbs4 .thumbshot"):
                tiktok_url = birthday_babe.find("a")["href"]
                img_tag = birthday_babe.find("img")
                img_src = img_tag.get("data-src", "")
                img_alt = img_tag.get("alt", "")
                
                thumb_text_tag = birthday_babe.find("span", class_="thumbtext")
                thumb_text = thumb_text_tag.text if thumb_text_tag else ""
                
                data['birthdays'].append({
                    "babe_url": tiktok_url,
                    "image_title": img_alt,
                    "image_src": img_src,
                    "thumb_text": thumb_text
                })

            return data 
        else:
            return {'api_error': response.text, 'code': response.status_code}

    def scrape_top_100(self, page_number: Union[int, None] = None):
        params = "/top100"
        if page_number:
            params = params + f"?page={page_number}"

        full_url = self.BASE_URL + params
        response = requests.get(full_url, headers=self.HEADERS, proxies=self.proxies)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Prepare the data dictionary
            data = {
                'models': []
            }

            # Loop through each model entry in the top 100
            for thumb in soup.select("div#thumbs span.thumbshot"):
                # Extract profile link and name
                profile_tag = thumb.find("a")
                profile_url = profile_tag["href"] if profile_tag else None
                name = profile_tag.text.strip() if profile_tag else None

                # Extract thumbnail image URL
                img_tag = thumb.find("img", class_="thumbimg")
                image_src = self.BASE_URL + (img_tag.get("data-src") or img_tag.get("src") or "") if img_tag else None

                # Extract ranking and rating
                thumbtext = thumb.find("div", class_="thumbtext")
                if thumbtext:
                    match = re.match(r"#(\d+):\s*(.+?)(\d+\.\d+/10)", thumbtext.get_text())
                    if match:
                        ranking = match.group(1)
                        name = match.group(2).strip()
                        rating = match.group(3)

                    # Extract movement
                    movement_tag = thumbtext.find("img", class_="listarrow")
                    movement = movement_tag["alt"] if movement_tag else None

                    # Append to the models list
                    data['models'].append({
                        "ranking": ranking,
                        "name": name,
                        "profile_url": self.BASE_URL + profile_url if profile_url else None,
                        "image_src": image_src,
                        "rating": rating,
                        "movement": movement
                    })

            return data
        else:
            return {'api_error': response.text, 'code': response.status_code}

    def scrape_top_100_pornstars(self, page_number: Union[int, None] = None):
        params = "/pornstartop100"
        if page_number:
            params = params + f"?page={page_number}"

        full_url = self.BASE_URL + params
        response = requests.get(full_url, headers=self.HEADERS, proxies=self.proxies)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Prepare the data dictionary
            data = {
                'models': []
            }

            # Loop through each model entry in the top 100
            for thumb in soup.select("div#thumbs span.thumbshot"):
                # Extract profile link and name
                profile_tag = thumb.find("a")
                profile_url = profile_tag["href"] if profile_tag else None
                name = profile_tag.text.strip() if profile_tag else None

                # Extract thumbnail image URL
                img_tag = thumb.find("img", class_="thumbimg")
                image_src = self.BASE_URL + (img_tag.get("data-src") or img_tag.get("src") or "") if img_tag else None

                # Extract ranking and rating
                thumbtext = thumb.find("div", class_="thumbtext")
                if thumbtext:
                    text_block = thumbtext.get_text(strip=True).split(':')
                    ranking = text_block[0].replace("#", "")  
                    name = text_block[1]

                    # Append to the models list
                    data['models'].append({
                        "ranking": ranking,
                        "name": name,
                        "profile_url": self.BASE_URL + profile_url if profile_url else None,
                        "image_src": image_src
                    })

            return data
        else:
            return {'api_error': response.text, 'code': response.status_code}

    def scrape_top_100_onlyfans(self, page_number: Union[int, None] = None):
        params = "/onlyfanstop100"
        if page_number:
            params = params + f"?page={page_number}"

        full_url = self.BASE_URL + params
        response = requests.get(full_url, headers=self.HEADERS, proxies=self.proxies)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Prepare the data dictionary
            data = {
                'models': []
            }

            # Loop through each model entry in the top 100
            for thumb in soup.select("div#thumbs span.thumbshot"):
                # Extract profile link and name
                profile_tag = thumb.find("a")
                profile_url = profile_tag["href"] if profile_tag else None
                name = profile_tag.text.strip() if profile_tag else None

                # Extract thumbnail image URL
                img_tag = thumb.find("img", class_="thumbimg")
                image_src = self.BASE_URL + (img_tag.get("data-src") or img_tag.get("src") or "") if img_tag else None

                # Extract ranking and rating
                thumbtext = thumb.find("div", class_="thumbtext")
                if thumbtext:
                    text_block = thumbtext.get_text(strip=True).split(':')
                    ranking = text_block[0].replace("#", "")  
                    name = text_block[1]

                    # Append to the models list
                    data['models'].append({
                        "ranking": ranking,
                        "name": name,
                        "profile_url": self.BASE_URL + profile_url if profile_url else None,
                        "image_src": image_src
                    })

            return data
        else:
            return {'api_error': response.text, 'code': response.status_code}

    def scrape_most_viewed(self, page_number: Union[int, None] = None):
        params = "/mostviewed100"
        if page_number:
            params = params + f"?page={page_number}"

        full_url = self.BASE_URL + params
        response = requests.get(full_url, headers=self.HEADERS, proxies=self.proxies)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Prepare the data dictionary
            data = {
                'models': []
            }

            # Loop through each model entry in the top 100
            for thumb in soup.select("div#thumbs span.thumbshot"):
                # Extract profile link and name
                profile_tag = thumb.find("a")
                profile_url = profile_tag["href"] if profile_tag else None
                name = profile_tag.text.strip() if profile_tag else None

                # Extract thumbnail image URL
                img_tag = thumb.find("img", class_="thumbimg")
                image_src = self.BASE_URL + (img_tag.get("data-src") or img_tag.get("src") or "") if img_tag else None

                # Extract ranking and rating
                thumbtext = thumb.find("div", class_="thumbtext")
                if thumbtext:
                    text_block = thumbtext.get_text(strip=True).split(':')
                    ranking = text_block[0].replace("#", "")  
                    name = text_block[1]

                    # Append to the models list
                    data['models'].append({
                        "ranking": ranking,
                        "name": name,
                        "profile_url": self.BASE_URL + profile_url if profile_url else None,
                        "image_src": image_src
                    })

            return data
        else:
            return {'api_error': response.text, 'code': response.status_code}

    def scrape_birthdays(self, day: Union[int, None] = None, month: Union[int, None] = None, page_number: Union[int, None] = None):
        # Construct the URL with optional day and month
        params = "/birthdays"
        
        # If day and month are provided, include them in the URL
        if day and month:
            params = f"/birthdays/{day:02d}-{month:02d}"  # Ensures leading zeros (e.g., 07-09)
        
        # Add pagination if provided
        if page_number:
            params += f"?page={page_number}"

        full_url = self.BASE_URL + params
        response = requests.get(full_url, headers={"User-Agent": "Mozilla/5.0"})

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Prepare the data dictionary
            data = {'models': []}

            # Loop through each model entry in the birthdays page
            for thumb in soup.select("div#thumbs div.thumbshot"):
                profile_tag = thumb.find("a")
                profile_url = profile_tag["href"] if profile_tag else None
                name = " ".join(profile_url.split('/')[2].split('_')) if profile_url else None

                # Extract thumbnail image URL
                img_tag = thumb.find("img", class_="thumbimg")
                image_src = self.BASE_URL + (img_tag.get("data-src") or img_tag.get("src") or "") if img_tag else None

                # Extract age from text
                thumbtext = thumb.find("span", class_="thumbtext")
                age = None
                if thumbtext:
                    match = re.search(r"(\d+)", thumbtext.get_text(strip=True))
                    if match:
                        age = match.group(1)

                # Append to the models list
                data['models'].append({
                    "name": name,
                    "age": age,
                    "profile_url": self.BASE_URL + profile_url if profile_url else None,
                    "image_src": image_src
                })

            return data
        else:
            return {'api_error': response.text, 'code': response.status_code}









    def scrape_index(self, letter: str):
        letter = letter.upper()
        if not letter.isalpha() or len(letter) != 1:
            return {'api_error': 'Invalid letter. Please provide a single alphabetic character.', 'code': 400}

        full_url = f"{self.BASE_URL}/index/{letter}"
        response = requests.get(full_url, headers={"User-Agent": "Mozilla/5.0"})

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Prepare the data dictionary
            data = {'models': []}

            # Find the unordered list containing the models
            ul_tag = soup.find_all("ul")[4]  # Adjust class based on actual HTML structure

            if not ul_tag:
                return {'api_error': 'No model list found on the page.', 'code': 404}

            # Loop through each <li> in the <ul>
            for li in ul_tag.find_all("li"):
                a_tag = li.find("a")
                if a_tag:
                    profile_url = a_tag.get("href")
                    name = a_tag.text.strip()
                    data['models'].append({
                        "name": name,
                        "profile_url": self.BASE_URL + profile_url if profile_url else None
                    })

            return data
        else:
            return {'api_error': response.text, 'code': response.status_code}