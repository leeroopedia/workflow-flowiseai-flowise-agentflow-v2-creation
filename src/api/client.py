"""
Base HTTP client for Flowise API.

Wraps requests with authentication, base URL configuration,
and consistent error handling.
"""

import logging
from typing import Any, Dict, Optional

import requests

logger = logging.getLogger(__name__)


class FlowiseClient:
    """Low-level HTTP client for the Flowise REST API.

    Args:
        base_url: Flowise server URL (e.g. ``http://localhost:3000``).
        api_key: Optional API key for authenticated requests.
        timeout: Request timeout in seconds.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:3000",
        api_key: Optional[str] = None,
        timeout: int = 120,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_base = f"{self.base_url}/api/v1"
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "x-request-from": "internal",
        })
        if api_key:
            self.session.headers["Authorization"] = f"Bearer {api_key}"

    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Send a GET request.

        Args:
            path: API path relative to ``/api/v1``.
            params: Optional query parameters.

        Returns:
            Parsed JSON response body.
        """
        url = f"{self.api_base}{path}"
        logger.debug("GET %s params=%s", url, params)
        resp = self.session.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def post(self, path: str, json: Optional[Dict[str, Any]] = None) -> Any:
        """Send a POST request.

        Args:
            path: API path relative to ``/api/v1``.
            json: Request body as a dict.

        Returns:
            Parsed JSON response body.
        """
        url = f"{self.api_base}{path}"
        logger.debug("POST %s", url)
        resp = self.session.post(url, json=json, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def put(self, path: str, json: Optional[Dict[str, Any]] = None) -> Any:
        """Send a PUT request.

        Args:
            path: API path relative to ``/api/v1``.
            json: Request body as a dict.

        Returns:
            Parsed JSON response body.
        """
        url = f"{self.api_base}{path}"
        logger.debug("PUT %s", url)
        resp = self.session.put(url, json=json, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def delete(self, path: str) -> Any:
        """Send a DELETE request.

        Args:
            path: API path relative to ``/api/v1``.

        Returns:
            Parsed JSON response body.
        """
        url = f"{self.api_base}{path}"
        logger.debug("DELETE %s", url)
        resp = self.session.delete(url, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()
