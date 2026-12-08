import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Union
from urllib.parse import urlencode
import re



class AuntMiaApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.BASE_URL = "https://www.auntmia.com"
        self.headers = headers
        self.proxies = proxies

    def scrape_feed(self) -> List[Dict[str, str]]:
        response = requests.get(self.BASE_URL, headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')

        items = []

        for item_div in soup.find_all("div", class_="grid-item"):
            try:
                if "fr" in item_div.get("class", []):
                    continue
                    
                thumbnail_url = item_div.find("img").get("data-src", "").strip()
                category = item_div.find("span", class_="headline").text.strip()
                link_url = item_div.find("a", id="thumb").get("href", "").strip()
                title = item_div.find("a", id="thumb").get("title", "").strip()

                items.append({
                    "thumbnail_url": thumbnail_url,
                    "category": category,
                    "link_url": link_url,
                    "title": title
                })
            except Exception as e:
                continue

        return items

    def scrape_category(self, category: Union[str, None] = None) -> List[Dict[str, str]]:
        category_url = f"{self.BASE_URL}/pics/{category}"
        response = requests.get(category_url, headers=self.headers, proxies=self.proxies)
        
        soup = BeautifulSoup(response.text, 'html.parser')
        items = []

        for item_div in soup.find_all("div", class_="grid-item"):
            try:
                # Skip any grid-item with 'fr' class (ads)
                if "fr" in item_div.get("class", []):
                    continue
                    
                thumbnail_url = item_div.find("img").get("data-src", "").strip()
                gallery_url = item_div.find("a", id="thumb").get("href", "").strip()
                title = item_div.find("a", id="thumb").get("title", "").strip()

                items.append({
                    "thumbnail_url": thumbnail_url,
                    "gallery_url": gallery_url,
                    "title": title,
                    "category": category
                })
            except Exception as e:
                continue

        return items

    def scrape_model(self, model_name: Union[str, None] = None) -> List[Dict[str, str]]:
        model_url = f"{self.BASE_URL}/models/{model_name}"
        response = requests.get(model_url, headers=self.headers, proxies=self.proxies)
        
        soup = BeautifulSoup(response.text, 'html.parser')
        items = []

        for item_div in soup.find_all("div", class_="grid-item"):
            try:
                # Skip any grid-item with 'fr' class (ads)
                if "fr" in item_div.get("class", []):
                    continue
                    
                thumbnail_elem = item_div.find("img")
                if not thumbnail_elem:
                    continue
                thumbnail_url = thumbnail_elem.get("data-src", "").strip()
                
                thumb_link = item_div.find("a", id="thumb")
                if not thumb_link:
                    continue
                gallery_url = thumb_link.get("href", "").strip()
                title = thumb_link.get("title", "").strip()

                items.append({
                    "thumbnail_url": thumbnail_url,
                    "gallery_url": gallery_url,
                    "title": title,
                    "category": model_name
                })
            except Exception as e:
                continue

        return items

    def scrape_search(self, search_query: Union[str, None] = None) -> List[Dict[str, str]]:
        if not search_query:
            return []
        
        # Convert spaces to dashes for the search query
        formatted_query = search_query.replace(" ", "-")
        search_url = f"{self.BASE_URL}/search/{formatted_query}"
        
        response = requests.get(search_url, headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')
        items = []

        for item_div in soup.find_all("div", class_="grid-item"):
            try:
                # Skip any grid-item with 'fr' class (ads)
                if "fr" in item_div.get("class", []):
                    continue
                    
                thumbnail_elem = item_div.find("img")
                if not thumbnail_elem:
                    continue
                thumbnail_url = thumbnail_elem.get("data-src", "").strip()
                
                thumb_link = item_div.find("a", id="thumb")
                if not thumb_link:
                    continue
                gallery_url = thumb_link.get("href", "").strip()
                title = thumb_link.get("title", "").strip()

                items.append({
                    "thumbnail_url": thumbnail_url,
                    "gallery_url": gallery_url,
                    "title": title,
                    "category": search_query
                })
            except Exception as e:
                continue

        return items

    def scrape_gallery(self, gallery_url: str, category: Union[str, None] = None) -> Dict[str, any]:
        """
        Scrape detailed information from a gallery page.
        
        Args:
            gallery_url (str): The URL of the gallery page to scrape.
            category (Union[str, None]): The category of the gallery (optional).
        
        Returns:
            Dict[str, any]: A dictionary containing site, title, model info, category info, tags,
                            images, and related content metadata.
        """
        response = requests.get(gallery_url, headers=self.headers, proxies=self.proxies)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        gallery_data = {
            "site": "",
            "title": "",
            "model_info": [],
            "category_info": [],
            "tags": [],
            "images": [],
            "related_content": []
        }

        try:
            title_section = soup.find("div", class_="title-section")
            if title_section and title_section.h1:
                gallery_data["title"] = title_section.h1.text.strip()

            info_div = soup.find("div", class_="grid-item info")
            if info_div:
                # Site
                site_item = info_div.find("div", class_="gallery-item").find("span", class_="gallery-title", string="Site")
                if site_item:
                    site_link = site_item.find_parent("div", class_="gallery-item").find("div", class_="gallery-content").find("a")
                    gallery_data["site"] = site_link.text.strip() if site_link else ""

                # Models
                model_item = info_div.find_all("div", class_="gallery-item")[1].find("span", class_="gallery-title", string="Models")
                if model_item:
                    model_links = model_item.find_parent("div", class_="gallery-item").find("div", class_="gallery-content").find_all("a")
                    gallery_data["model_info"] = [
                        {"name": link.text.strip(), "url": f"{self.BASE_URL}{link.get('href', '').strip()}"}
                        for link in model_links
                    ]

                # Categories (used as tags)
                category_item = info_div.find_all("div", class_="gallery-item")[2].find("span", class_="gallery-title", string="Categories")
                if category_item:
                    category_links = category_item.find_parent("div", class_="gallery-item").find("div", class_="gallery-content").find_all("a")
                    gallery_data["tags"] = [
                        {"name": link.text.strip(), "url": link.get("href", "").strip()}
                        for link in category_links
                    ]
                    gallery_data["category_info"] = [tag["name"] for tag in gallery_data["tags"]]


            # Extract images
            gallery_container = soup.find("div", id="gallery-container")
            if gallery_container:
                for grid_item in gallery_container.find_all("div", class_="grid-item"):
                    if "fr" in grid_item.get("class", []):  # Skip ads
                        continue
                    img = grid_item.find("img")
                    if img:
                        thumbnail_url = img.get("data-src", "").strip()
                        full_image_url = grid_item.find("div", class_="rel-link").get("data-src", "").strip() if grid_item.find("div", class_="rel-link") else ""
                        gallery_data["images"].append({
                            "thumbnail_url": thumbnail_url,
                            "full_image_url": full_image_url,
                            "width": img.get("width", ""),
                            "height": img.get("height", "")
                        })

            # Extract related content
            for grid_item in gallery_container.find_all("div", class_="grid-item"):
                if "fr" in grid_item.get("class", []) or "info" in grid_item.get("class", []):
                    continue
                related_link = grid_item.find("a")
                if related_link and related_link.find("span", class_="headline", string="RELATED"):
                    thumbnail_img = related_link.find("img")
                    gallery_data["related_content"].append({
                        "title": related_link.get("title", "").strip(),
                        "url": related_link.get("href", "").strip(),
                        "thumbnail_url": thumbnail_img.get("data-src", "").strip() if thumbnail_img else "",
                        "width": thumbnail_img.get("width", "") if thumbnail_img else "",
                        "height": thumbnail_img.get("height", "") if thumbnail_img else ""
                    })

            # Add category to category_info if provided
            if category and category not in gallery_data["category_info"]:
                gallery_data["category_info"].append(category)

        except Exception as e:
            return {'error': str(e)}

        return gallery_data

      

    def search_pornstars(
        self,
        race: str = None,
        nationality: str = None,
        body: str = None
    ) -> List[Dict[str, str]]:
        """
        Searches the AuntMia pornstars endpoint using the provided filters and returns scraped data.
        
        Args:
            race (str, optional): Race filter (e.g., 'latina', 'white', 'black', 'asian', 'arab').
            nationality (str, optional): Nationality filter (e.g., 'argentine', 'american').
            body (str, optional): Body type filter (e.g., 'curvy', 'chubby', 'slim', 'petite', 'busty', 'bbw').
       
        Returns:
            List[Dict[str, str]]: List of dictionaries containing scraped data (thumbnail_url, gallery_url, title, category).
        """
        # Construct the URL
        url_parts = [f"{self.BASE_URL}/pornstars"]
        
        # Add race if provided
        if race and race.lower() != "all":
            url_parts.append(race.lower().replace(" ", "-"))
        
        # Add nationality if provided
        if nationality and nationality.lower() != "all":
            url_parts.append(nationality.lower().replace(" ", "-"))
        
        # Add body type if provided
        if body and body.lower() != "all":
            url_parts.append(body.lower().replace(" ", "-"))
        
        # Join parts to form the final URL
        search_url = "/".join(url_parts).rstrip("/")
        
        # Initialize result list
        items = []
        
        try:
            # Make the HTTP request
            response = requests.get(search_url, headers=self.headers, proxies=self.proxies)
            response.raise_for_status()  # Raise an exception for bad status codes
            
            # Parse the response
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find the gallery container
            gallery_container = soup.find("div", id="gallery-container", class_="grid")
            if not gallery_container:
                return []
            
            # Scrape items
            for item_div in gallery_container.find_all("div", class_="grid-item"):
                try:
                    # Skip any grid-item with 'fr' class (ads)
                    if "fr" in item_div.get("class", []):
                        continue
                    
                    # Extract thumbnail URL
                    thumbnail_elem = item_div.find("img")
                    if not thumbnail_elem:
                        continue
                    # Use src if available, fallback to data-src for lazy-loaded images
                    thumbnail_url = thumbnail_elem.get("src") or thumbnail_elem.get("data-src", "").strip()
                    if not thumbnail_url:
                        continue
                    
                    # Extract gallery URL and title
                    thumb_link = item_div.find("a", id="thumb")
                    if not thumb_link:
                        continue
                    gallery_url = thumb_link.get("href", "").strip()
                    if not gallery_url.startswith("http"):
                        gallery_url = f"{self.BASE_URL}{gallery_url}"
                    
                    # Extract title from headline or thumb link
                    headline = item_div.find("span", class_="headline")
                    title = headline.get_text().strip() if headline else thumb_link.get("title", "").strip()
                    if not title:
                        continue
                    
                    # Create category string from filters
                    category_parts = []
                    if race and race.lower() != "all":
                        category_parts.append(race)
                    if nationality and nationality.lower() != "all":
                        category_parts.append(nationality)
                    if body and body.lower() != "all":
                        category_parts.append(body)
                    category = " ".join(category_parts) if category_parts else "all"
                    
                    items.append({
                        "thumbnail_url": thumbnail_url,
                        "gallery_url": gallery_url,
                        "title": title,
                        "category": category
                    })
                except Exception as e:
                    continue
                    
        except requests.RequestException as e:
            return []
        
        return items