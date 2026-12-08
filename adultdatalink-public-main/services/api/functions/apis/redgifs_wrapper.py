from typing import Optional, Dict, Union, List
from redgifs import API, MediaType, Order
from redgifs.models import SearchResult, CreatorResult, CreatorsResult, TagSuggestion

class RedGifsApi(object):
    def __init__(self, proxy: Union[str, None] = None):
        self.api = API(proxy=proxy)
        self.api.login()

    def get_tags(self, trending: bool = True) -> List[Dict[str, Union[str, int]]]:
        """Get tags from RedGifs, sorted by count if trending is True."""
        if trending:
            tags = self.api.get_trending_tags()
            sorted_tags = sorted(tags, key=lambda item: item['count'], reverse=True)
            return sorted_tags
        else:
            tags = self.api.get_tags()
            return tags

    def get_media(self, trending: bool = True, media_type: Union[str, None] = None) -> Union[List, None]:
        """Get trending GIFs or images based on media_type."""
        if media_type == 'gif' and trending:
            return self.api.get_trending_gifs()
        elif media_type == 'image' and trending:
            return self.api.get_trending_images()
        return None

    def get_gif(self, gif_id: Union[str, None] = None):
        """Get details of a single GIF by its ID."""
        if gif_id:
            return self.api.get_gif(gif_id)
        return None

    def get_creator(self, username: Union[str, None] = None, page: Union[int, None] = None, count: Union[int, None] = None, order: Order = Order.RECENT, media_type: MediaType = MediaType.GIF) -> Union[CreatorResult, None]:
        """Search for a RedGifs creator by username with optional order and media type."""
        if username:
            return self.api.search_creator(username=username, page=page or 1, count=count or 80, order=order, type=media_type)
        return None

    def search_media(self, search_text: Union[str, None] = None, media_type: Union[str, None] = None, page: Union[int, None] = None, count: Union[int, None] = None, order: Order = Order.TRENDING) -> Union[SearchResult, Dict[str, str]]:
        """Search for GIFs or images based on search text, media type, and order."""
        try:
            if media_type == 'gif' and search_text:
              return self.api.search_gif(search_text=search_text, order=order, count=count or 80, page=page or 1)
            elif media_type == 'image' and search_text:
              return self.api.search_image(search_text=search_text, order=order, count=count or 80, page=page or 1)

            return {'error': 'Invalid media_type or search_text'}
        except Exception as e:
            return {'error': str(e)}

    def get_web_urls(self, query: Union[str, None] = None, order: Order = Order.TRENDING, count: int = 80, page: int = 1) -> List[str]:
        """Get web URLs for GIFs based on a search query with optional order, count, and page."""
        if query:
            search = self.api.search(search_text=query, order=order, count=count, page=page).gifs
            return [gif.urls.web_url for gif in search]
        return []

    def get_embed_url(self, web_url: Union[str, None] = None) -> Union[str, None]:
        """Convert a web URL to an embed URL."""
        if web_url:
            return web_url.replace('/watch/', '/ifr/')
        return None

    def get_feeds(self, count: int = 30, page: int = 1, media_type: MediaType = MediaType.GIF) -> SearchResult:
        """Get RedGifs feeds from 'Top This Week' section with optional count, page, and media type."""
        return self.api.get_top_this_week(count=count, page=page, type=media_type)

    def fetch_tag_suggestions(self, query: Union[str, None] = None):
        """Get tag suggestions from RedGifs based on a query."""
        if query:
            return self.api.fetch_tag_suggestions(query)
        return []

    def search_creators(self, page: int = 1, order: Order = Order.RECENT, verified: bool = False, tags: Optional[List[str]] = None) -> CreatorsResult:
        """Search for RedGifs creators with optional page, order, verified status, and tags."""
        return self.api.search_creators(page=page, order=order, verified=verified, tags=tags)