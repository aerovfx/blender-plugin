"""Pixibox API client for Blender plugin.

Maps to the Enterprise API mounted at /api/v1/ and the export API at /api/export/.
See server/src/routes/enterprise.ts and server/src/routes/export.ts for the backend.
"""

import json
import urllib.request
import urllib.error
import os
from typing import Optional, Dict, Any, Tuple, List


class PixiboxAPI:
    """API client for Pixibox.ai services."""

    # Default base URL — the production server origin.
    BASE_URL = "https://pixibox.ai"
    TIMEOUT = 30

    def __init__(self, api_key: str, base_url: str = ""):
        """Initialize API client with API key.

        Args:
            api_key: Enterprise API key (created via POST /api/v1/keys).
            base_url: Optional server origin override (e.g. http://localhost:8080).
        """
        self.api_key = api_key
        self.base_url = (base_url or self.BASE_URL).rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "Blender-Pixibox-Plugin/3.0",
        }

    # ── internal helpers ──────────────────────────────────────

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _json_request(
        self,
        method: str,
        path: str,
        data: Optional[dict] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Make JSON HTTP request, return parsed response."""
        url = self._url(path)
        body = json.dumps(data).encode("utf-8") if data else None
        req = urllib.request.Request(
            url, method=method, headers=self.headers, data=body
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.TIMEOUT) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            try:
                err = json.loads(error_body)
                msg = err.get("error", {})
                if isinstance(msg, dict):
                    msg = msg.get("message", str(e))
            except (json.JSONDecodeError, AttributeError):
                msg = error_body or str(e)
            raise RuntimeError(f"API Error ({e.code}): {msg}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Connection Error: {e.reason}") from e

    # ── generation ────────────────────────────────────────────

    def generate(
        self, input_type: str, input_data: str, model: str
    ) -> Tuple[bool, Optional[str], str]:
        """Start a 3D generation request.

        Calls POST /api/v1/generate (Enterprise API).

        Args:
            input_type: 'image' or 'text'
            input_data: For image → a publicly accessible URL.
                        For text  → the text prompt.
            model: AI model slug (e.g., 'trellis-2', 'hunyuan-3d')

        Returns:
            Tuple of (success, generation_id, message)
        """
        try:
            # Map plugin types to backend types
            type_map = {"image": "image_to_3d", "text": "text_to_3d"}
            gen_type = type_map.get(input_type)
            if not gen_type:
                return False, None, f"Invalid input_type: {input_type!r}. Use 'image' or 'text'."

            # For images: if input_data is a local file path, upload first
            actual_input = input_data
            if gen_type == "image_to_3d" and os.path.isfile(input_data):
                ok, img_url, msg = self.upload_image(input_data)
                if not ok:
                    return False, None, f"Image upload failed: {msg}"
                actual_input = img_url

            payload: Dict[str, Any] = {
                "type": gen_type,
                "input": actual_input,
                "model": model,
            }

            data = self._json_request("POST", "/api/v1/generate", data=payload)
            gen_id = data.get("id")
            return True, gen_id, "Generation started successfully"

        except RuntimeError as e:
            return False, None, str(e)
        except Exception as e:
            return False, None, f"Error: {str(e)}"

    def check_status(self, generation_id: str) -> Tuple[str, Optional[str], str]:
        """Check generation status.

        Calls GET /api/v1/generations/:id (Enterprise API).

        Args:
            generation_id: ID returned from generate()

        Returns:
            Tuple of (status, output_url, message)
            status: 'pending', 'processing', 'completed', 'failed'
        """
        try:
            data = self._json_request("GET", f"/api/v1/generations/{generation_id}")
            status = data.get("status", "unknown")
            output_url = data.get("modelUrl")  # backend returns 'modelUrl'
            message = data.get("errorMessage", "")
            return status, output_url, message

        except RuntimeError as e:
            return "error", None, str(e)
        except Exception as e:
            return "error", None, str(e)

    # ── download ──────────────────────────────────────────────

    def download_model(self, url: str, filepath: str) -> Tuple[bool, str]:
        """Download 3D model from URL (e.g., GCS signed URL).

        Args:
            url: Download URL (the 'modelUrl' from check_status)
            filepath: Local file path to save to

        Returns:
            Tuple of (success, message)
        """
        try:
            req = urllib.request.Request(url)
            # Don't send auth headers to GCS signed URLs
            with urllib.request.urlopen(req, timeout=120) as response:
                with open(filepath, "wb") as f:
                    while True:
                        chunk = response.read(8192)
                        if not chunk:
                            break
                        f.write(chunk)
            return True, f"Downloaded to {filepath}"
        except Exception as e:
            return False, str(e)

    def upload_image(self, filepath: str) -> Tuple[bool, Optional[str], str]:
        """Upload image to Pixibox storage via POST /api/v1/upload.

        The returned URL can be used as ``input`` for generate(image_to_3d).

        Args:
            filepath: Local image file path

        Returns:
            Tuple of (success, image_url, message)
        """
        import mimetypes

        if not os.path.exists(filepath):
            return False, None, "File not found"

        mime = mimetypes.guess_type(filepath)[0] or "image/png"
        filename = os.path.basename(filepath)

        with open(filepath, "rb") as f:
            image_data = f.read()

        boundary = "----PixiboxUploadBoundary"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
            f"Content-Type: {mime}\r\n\r\n"
        ).encode("utf-8") + image_data + f"\r\n--{boundary}--\r\n".encode("utf-8")

        url = self._url("/api/v1/upload")
        headers = dict(self.headers)
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"

        try:
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
                img_url = data.get("url")
                if img_url:
                    return True, img_url, "Image uploaded"
                return False, None, "No URL in response"
        except urllib.error.HTTPError as e:
            return False, None, f"Upload failed ({e.code})"
        except Exception as e:
            return False, None, str(e)

    # ── models ────────────────────────────────────────────────

    def list_models(self) -> Tuple[bool, list, str]:
        """Get available AI models.

        Calls GET /api/v1/models (public, no auth required).

        Returns:
            Tuple of (success, models_list, message)
        """
        try:
            data = self._json_request("GET", "/api/v1/models")
            models = data.get("models", [])
            return True, models, ""
        except Exception as e:
            return False, [], str(e)

    # ── auth validation ───────────────────────────────────────

    def validate_api_key(self) -> Tuple[bool, str]:
        """Validate API key via GET /api/v1/auth/validate.

        Returns:
            Tuple of (is_valid, message)
        """
        try:
            data = self._json_request("GET", "/api/v1/auth/validate")
            if data.get("valid"):
                user = data.get("user", {})
                return True, f"Valid — {user.get('email', 'unknown')} ({user.get('tier', '?')})"
            return False, "API key validation failed"
        except RuntimeError as e:
            if "401" in str(e):
                return False, "Invalid API key (401 Unauthorized)"
            return False, str(e)
        except Exception as e:
            return False, str(e)

    # ── export (format conversion) ────────────────────────────

    def export_usd(
        self, generation_id: str, format: str = "usda"
    ) -> Tuple[bool, Optional[str], str]:
        """Get export download URL for USD/other formats.

        Calls GET /api/export/:generationId/:format

        Args:
            generation_id: ID of generation to export
            format: 'usda', 'usdz', 'obj', 'stl', 'glb'

        Returns:
            Tuple of (success, download_url, message)
        """
        try:
            data = self._json_request("GET", f"/api/export/{generation_id}/{format}")
            download_url = data.get("url")
            if download_url:
                return True, download_url, f"Export ready ({format})"
            else:
                return False, None, "No download URL in response"
        except RuntimeError as e:
            return False, None, str(e)
        except Exception as e:
            return False, None, str(e)

    def export_usdz(self, generation_id: str) -> Tuple[bool, Optional[str], str]:
        """Convenience: export as USDZ."""
        return self.export_usd(generation_id, format="usdz")

    def download_usd(self, url: str, save_path: str) -> Tuple[bool, str]:
        """Download USD file from export URL.

        Args:
            url: Download URL from export_usd()
            save_path: Local file path

        Returns:
            Tuple of (success, message)
        """
        return self.download_model(url, save_path)

    # ── list generations ──────────────────────────────────────

    def get_scene_list(self, limit: int = 10) -> Tuple[bool, list, str]:
        """Get user's recent generations via GET /api/v1/generations.

        Args:
            limit: Max results (1-100)

        Returns:
            Tuple of (success, scenes_list, message)
        """
        try:
            data = self._json_request("GET", f"/api/v1/generations?limit={limit}")
            generations = data.get("generations", [])
            return True, generations, ""
        except Exception as e:
            return False, [], str(e)
