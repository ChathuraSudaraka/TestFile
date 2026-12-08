import requests
from typing import Union, Dict, List
from urllib.parse import urlencode

class RedtubeApi(object):
    def __init__(self, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.API_BASE_URL = "https://api.redtube.com/"
        self.API_HEADERS = headers or {"Content-Type": "application/json"}
        self.proxies = proxies

    def _make_request(self, data_param: str, params: Dict) -> Dict:
        """Helper method to make API requests."""
        params['output'] = 'json'
        params['data'] = data_param
        full_url = f"{self.API_BASE_URL}?{urlencode(params)}"
        try:
            response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
            if response.status_code == 200:
                return response.json()
            return {'api_error': response.text, 'code': response.status_code}
        except requests.RequestException as e:
            return {'message': f'Error accessing API: {str(e)}', 'code': 500}

    def searchVideos(self, category: Union[str, None] = None, page: Union[int, None] = 1, 
                     search: Union[str, None] = None, tags: Union[List[str], None] = None, 
                     stars: Union[List[str], None] = None, thumbsize: Union[str, None] = None, 
                     ordering: Union[str, None] = None, period: Union[str, None] = None) -> Dict:
        """Retrieves video list, filtered by multiple parameters."""
        params = {'page': page}
        if category:
            params['category'] = category
        if search:
            params['search'] = search
        if tags:
            params['tags[]'] = tags
        if stars:
            params['stars[]'] = stars
        if thumbsize in ['medium', 'small', 'big', 'all', 'medium1', 'medium2']:
            params['thumbsize'] = thumbsize
        if ordering in ['newest', 'mostviewed', 'rating']:
            params['ordering'] = ordering
        if period in ['weekly', 'monthly', 'alltime'] and ordering:
            params['period'] = period
        return self._make_request('redtube.Videos.searchVideos', params)

    def getVideoById(self, video_id: Union[str, None] = None, thumbsize: Union[str, None] = None) -> Dict:
        """Retrieves details for a specific video by ID."""
        params = {'video_id': video_id}
        if thumbsize in ['medium', 'small', 'big', 'all', 'medium1', 'medium2']:
            params['thumbsize'] = thumbsize
        return self._make_request('redtube.Videos.getVideoById', params)

    def isVideoActive(self, video_id: Union[str, None] = None) -> Dict:
        """Checks if a video is active."""
        params = {'video_id': video_id}
        return self._make_request('redtube.Videos.isVideoActive', params)

    def getVideoEmbedCode(self, video_id: Union[str, None] = None) -> Dict:
        """Retrieves the embed code for a specific video."""
        params = {'video_id': video_id}
        return self._make_request('redtube.Videos.getVideoEmbedCode', params)

    def getDeletedVideos(self, page: Union[int, None] = 1) -> Dict:
        """Retrieves a list of deleted videos."""
        params = {'page': page}
        return self._make_request('redtube.Videos.getDeletedVideos', params)

    def getCategoriesList(self) -> Dict:
        """Retrieves a list of video categories."""
        return self._make_request('redtube.Categories.getCategoriesList', {})

    def getTagList(self) -> Dict:
        """Retrieves a list of tags."""
        return self._make_request('redtube.Tags.getTagList', {})

    def getStarList(self) -> Dict:
        """Retrieves a list of stars."""
        return self._make_request('redtube.Stars.getStarList', {})

    def getStarDetailedList(self) -> Dict:
        """Retrieves a detailed list of stars."""
        return self._make_request('redtube.Stars.getStarDetailedList', {})