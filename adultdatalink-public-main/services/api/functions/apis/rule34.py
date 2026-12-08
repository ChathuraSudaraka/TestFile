import requests
from typing import Union, Dict, List
from urllib.parse import urlencode
import xmltodict
import json

class Rule34Api(object):
    def __init__(self, user_id: str = None, api_key: str = None, proxies: Union[dict, None] = None, headers: Union[dict, None] = None):
        self.API_BASE_URL = "https://api.rule34.xxx/index.php"
        self.API_HEADERS = {"Content-Type": "application/json"} if headers is None else headers
        self.proxies = proxies
        self.user_id = user_id
        self.api_key = api_key

    def _build_url(self, endpoint: str, params: Dict) -> str:
        """Helper method to construct API URLs with query parameters."""
        query_params = params.copy()
        if self.user_id and self.api_key:
            query_params["user_id"] = self.user_id
            query_params["api_key"] = self.api_key
        return f"{self.API_BASE_URL}?{urlencode(query_params)}"

    def _clean_dict(self, data: Union[Dict, List]) -> Union[Dict, List]:
        """Recursively remove '@' prefix from dictionary keys."""
        if isinstance(data, dict):
            cleaned = {}
            for key, value in data.items():
                # Remove '@' prefix if present
                new_key = key[1:] if key.startswith('@') else key
                cleaned[new_key] = self._clean_dict(value)
            return cleaned
        elif isinstance(data, list):
            return [self._clean_dict(item) for item in data]
        return data

    def _parse_response(self, response: requests.Response, json_flag: Union[int, None]) -> Union[Dict, str]:
        """Parse API response, handling both JSON and XML formats."""
        if response.status_code != 200:
            return {"api_error": response.text, "code": response.status_code}

        if json_flag:
            try:
                return response.json()
            except ValueError:
                try:
                    # Parse XML and convert to JSON-compatible dict
                    parsed_xml = xmltodict.parse(response.text)
                    # Convert to JSON string and back to dict, then clean '@' prefixes
                    parsed_dict = json.loads(json.dumps(parsed_xml))
                    return self._clean_dict(parsed_dict)
                except Exception as e:
                    return {"message": f"Failed to parse response as JSON or XML: {str(e)}", "code": 500}
        return response.text

    def search_posts(self, tags: Union[str, None] = None, limit: Union[int, None] = 100, pid: Union[int, None] = 0, cid: Union[int, None] = None, id: Union[int, None] = None, json: Union[int, None] = 1) -> Dict:
        """
        Retrieve posts based on tags and other parameters.

        Args:
            tags (str, optional): Tags to search for (e.g., "boobs+ass" or "boobs%2Bass"). Normalized to space-separated.
            limit (int, optional): Number of posts to retrieve (max 1000).
            pid (int, optional): Page number.
            cid (int, optional): Change ID in Unix time.
            id (int, optional): Specific post ID.
            json (int, optional): Set to 1 for JSON response (default: 1).

        Returns:
            Dict: API response or error details.
        """
        params = {
            "page": "dapi",
            "s": "post",
            "q": "index",
            "json": json
        }
        if tags:
            # Normalize tags: replace '+' or '%2B' with spaces
            normalized_tags = tags.replace("+", " ").replace("%2B", " ").strip()
            if not normalized_tags:
                return {"message": "Invalid tags provided", "code": 400}
            params["tags"] = normalized_tags
        if limit:
            params["limit"] = min(limit, 1000)  # Enforce max limit
        if pid:
            params["pid"] = pid
        if cid:
            params["cid"] = cid
        if id:
            params["id"] = id

        full_url = self._build_url(endpoint="", params=params)
        try:
            response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
            data = self._parse_response(response, json)
            return {**params, "data": data}
        except requests.RequestException as e:
            return {"message": f"Error fetching posts: {str(e)}", "code": 500}

    def search_deleted_posts(self, last_id: Union[int, None] = None, json: Union[int, None] = 1) -> Dict:
        """
        Retrieve deleted posts above a specified last_id.

        Args:
            last_id (int, optional): Return posts with IDs above this value.
            json (int, optional): Set to 1 for JSON response (default: 1).

        Returns:
            Dict: API response or error details.
        """
        params = {
            "page": "dapi",
            "s": "post",
            "q": "index",
            "deleted": "show",
            "json": json
        }
        if last_id:
            params["last_id"] = last_id

        full_url = self._build_url(endpoint="", params=params)
        try:
            response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
            data = self._parse_response(response, json)
            return {**params, "data": data}
        except requests.RequestException as e:
            return {"message": f"Error fetching deleted posts: {str(e)}", "code": 500}

    def get_comments(self, post_id: Union[int, None] = None, json: Union[int, None] = 1) -> Dict:
        """
        Retrieve comments for a specific post.

        Args:
            post_id (int, optional): ID of the post to retrieve comments for.
            json (int, optional): Set to 1 for JSON response (default: 1).

        Returns:
            Dict: API response or error details.
        """
        params = {
            "page": "dapi",
            "s": "comment",
            "q": "index",
            "json": json
        }
        if post_id:
            params["post_id"] = post_id

        full_url = self._build_url(endpoint="", params=params)
        try:
            response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
            data = self._parse_response(response, json)
            return {**params, "data": data}
        except requests.RequestException as e:
            return {"message": f"Error fetching comments: {str(e)}", "code": 500}

    def get_tags(self, id: Union[int, None] = None, limit: Union[int, None] = 100, json: Union[int, None] = 1) -> Dict:
        """
        Retrieve tags from the database.

        Args:
            id (int, optional): Specific tag ID to retrieve.
            limit (int, optional): Number of tags to retrieve (default: 100).
            json (int, optional): Set to 1 for JSON response (default: 1).

        Returns:
            Dict: API response or error details.
        """
        params = {
            "page": "dapi",
            "s": "tag",
            "q": "index",
            "json": json,
            "limit": min(limit, 100)  # Enforce default limit
        }
        if id:
            params["id"] = id

        full_url = self._build_url(endpoint="", params=params)
        try:
            response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
            data = self._parse_response(response, json)
            return {**params, "data": data}
        except requests.RequestException as e:
            return {"message": f"Error fetching tags: {str(e)}", "code": 500}

    def autocomplete(self, query: Union[str, None] = None) -> Dict:
        """
        Retrieve tag autocomplete suggestions.

        Args:
            query (str, optional): Partial tag to search for.

        Returns:
            Dict: API response or error details.
        """
        params = {"q": query} if query else {}
        full_url = f"https://api.rule34.xxx/autocomplete.php?{urlencode(params)}"
        try:
            response = requests.get(full_url, headers=self.API_HEADERS, proxies=self.proxies)
            if response.status_code == 200:
                try:
                    data = response.json()
                except ValueError:
                    try:
                        parsed_xml = xmltodict.parse(response.text)
                        data = json.loads(json.dumps(parsed_xml))
                        data = self._clean_dict(data)
                    except Exception as e:
                        data = response.text
                return {**params, "data": data}
            else:
                return {"api_error": response.text, "code": response.status_code}
        except requests.RequestException as e:
            return {"message": f"Error fetching autocomplete: {str(e)}", "code": 500}