"""
Pixibox API client for communicating with Pixibox.ai backend
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


class PixiboxAPI:
    """Client for Pixibox.ai API"""

    def __init__(
        self,
        api_token: str,
        api_url: str = "https://api.pixibox.ai",
    ) -> None:
        """
        Initialize Pixibox API client

        Args:
            api_token: Authentication token from Pixibox.ai
            api_url: Base URL for Pixibox API (default: https://api.pixibox.ai)
        """
        self.api_token = api_token
        self.api_url = api_url.rstrip("/")
        self.timeout = 30

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Make HTTP request to API

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Request body data
            headers: Additional headers

        Returns:
            Parsed JSON response

        Raises:
            RuntimeError: If request fails
        """
        url = urljoin(self.api_url, endpoint)

        req_headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }
        if headers:
            req_headers.update(headers)

        req_data = None
        if data:
            req_data = json.dumps(data).encode("utf-8")

        try:
            request = Request(url, data=req_data, headers=req_headers, method=method)
            with urlopen(request, timeout=self.timeout) as response:
                response_data = response.read().decode("utf-8")
                return json.loads(response_data) if response_data else {}
        except HTTPError as e:
            error_body = e.read().decode("utf-8")
            try:
                error_data = json.loads(error_body)
                error_msg = error_data.get("error", str(e))
            except json.JSONDecodeError:
                error_msg = error_body or str(e)
            raise RuntimeError(f"API Error ({e.code}): {error_msg}") from e
        except URLError as e:
            raise RuntimeError(f"Connection Error: {e.reason}") from e
        except Exception as e:
            raise RuntimeError(f"Request failed: {str(e)}") from e

    def generate(
        self,
        mode: str,
        prompt: str,
        model: str,
        image_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate 3D model from text or image

        Args:
            mode: "text-to-3d" or "image-to-3d"
            prompt: Text description for generation
            model: AI model identifier (e.g., "nvidia-edify", "hunyuan-3d")
            image_path: Path to image file for image-to-3d mode

        Returns:
            Generation result with id, status, etc.

        Raises:
            RuntimeError: If generation request fails
        """
        if mode not in ("text-to-3d", "image-to-3d"):
            raise ValueError(f"Invalid mode: {mode}")

        request_data = {
            "mode": mode,
            "prompt": prompt,
            "model": model,
        }

        if mode == "image-to-3d" and image_path:
            # For image uploads, we'd use multipart/form-data
            # This is a simplified implementation
            with open(image_path, "rb") as f:
                image_data = f.read()
            request_data["image"] = image_data.hex()

        return self._make_request("POST", "/api/v1/generations", request_data)

    def get_generation(self, generation_id: str) -> Dict[str, Any]:
        """
        Get generation details

        Args:
            generation_id: ID of generation to retrieve

        Returns:
            Generation details including status, model URLs, etc.

        Raises:
            RuntimeError: If request fails
        """
        return self._make_request("GET", f"/api/v1/generations/{generation_id}")

    def list_generations(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        List all generations for authenticated user

        Args:
            limit: Maximum number of results
            offset: Pagination offset

        Returns:
            List of generation objects
        """
        endpoint = f"/api/v1/generations?limit={limit}&offset={offset}"
        response = self._make_request("GET", endpoint)
        return response.get("generations", [])

    def download_model(
        self,
        generation_id: str,
        format: str = "glb",
    ) -> Optional[str]:
        """
        Download generated model file

        Args:
            generation_id: ID of generation
            format: Download format ("glb", "usd", "usdz")

        Returns:
            Local file path where model was saved

        Raises:
            RuntimeError: If download fails
        """
        if format not in ("glb", "usd", "usdz"):
            raise ValueError(f"Invalid format: {format}")

        gen_data = self.get_generation(generation_id)

        # Get download URL based on format
        download_url = None
        if format == "glb":
            download_url = gen_data.get("glb_url")
        elif format == "usd":
            download_url = gen_data.get("usd_url")
        elif format == "usdz":
            download_url = gen_data.get("usdz_url")

        if not download_url:
            raise RuntimeError(f"No {format} download available for generation {generation_id}")

        # Download file to temp directory
        try:
            from urllib.request import urlretrieve

            temp_dir = Path.home() / ".pixibox" / "downloads"
            temp_dir.mkdir(parents=True, exist_ok=True)

            filename = f"{generation_id}.{format}"
            filepath = temp_dir / filename

            urlretrieve(download_url, str(filepath))
            return str(filepath)
        except Exception as e:
            raise RuntimeError(f"Failed to download model: {str(e)}") from e

    def export_generation(
        self,
        generation_id: str,
        format: str = "glb",
    ) -> Dict[str, Any]:
        """
        Export/convert generation to specified format

        Args:
            generation_id: ID of generation
            format: Target format ("glb", "usd", "usdz")

        Returns:
            Export job details with status and download URL

        Raises:
            RuntimeError: If export request fails
        """
        data = {
            "generation_id": generation_id,
            "format": format,
        }
        return self._make_request("POST", "/api/v1/export", data)

    def get_user_info(self) -> Dict[str, Any]:
        """
        Get current user information

        Returns:
            User profile including tier, usage limits, etc.
        """
        return self._make_request("GET", "/api/v1/user")

    def check_quota(self) -> Dict[str, Any]:
        """
        Check generation quota and usage

        Returns:
            Quota information including generations remaining, plan type, etc.
        """
        return self._make_request("GET", "/api/v1/user/quota")

    def list_models(self) -> List[Dict[str, Any]]:
        """
        List all available AI models

        Returns:
            List of available models with metadata
        """
        response = self._make_request("GET", "/api/v1/models")
        return response.get("models", [])

    def health_check(self) -> bool:
        """
        Check if API is accessible and token is valid

        Returns:
            True if API is healthy and authenticated, False otherwise
        """
        try:
            self._make_request("GET", "/api/v1/health")
            return True
        except Exception:
            return False
