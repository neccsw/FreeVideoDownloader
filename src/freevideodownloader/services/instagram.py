from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any, Callable

import requests

from freevideodownloader.config import Settings
from freevideodownloader.domain import MediaAsset, MediaBundle, MediaType
from freevideodownloader.domain.errors import ConfigurationError, DownloaderError


Parser = Callable[[dict[str, Any]], list[MediaAsset]]


class InstagramRapidApiFallback:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def download(self, url: str) -> MediaBundle:
        if not self.settings.rapidapi_key:
            raise ConfigurationError("No Instagram fallback API key configured.")

        self.settings.download_dir.mkdir(parents=True, exist_ok=True)
        clean_url = self._clean_url(url)
        last_error = ""

        for api in self._apis(clean_url):
            try:
                response = requests.get(
                    api["url"],
                    headers={
                        "x-rapidapi-key": self.settings.rapidapi_key,
                        "x-rapidapi-host": api["host"],
                        "Content-Type": "application/json",
                    },
                    params=api["querystring"],
                    timeout=15,
                )
                response.raise_for_status()
                assets = api["parser"](response.json())
                if assets:
                    return MediaBundle(assets=assets, source="instagram")
            except Exception as exc:
                last_error = str(exc)
                continue

        raise DownloaderError(f"Instagram fallback APIs failed. Last error: {last_error}")

    def _clean_url(self, url: str) -> str:
        match = re.search(r"(?:/p/|/reel/|/tv/)([\w-]+)", url)
        if match:
            return f"https://www.instagram.com/p/{match.group(1)}/"
        return url

    def _apis(self, clean_url: str) -> list[dict[str, Any]]:
        return [
            {
                "url": "https://instagram.p.rapidapi.com/post",
                "host": "instagram.p.rapidapi.com",
                "querystring": {"url": clean_url},
                "parser": self._parse_api_instagram,
            },
            {
                "url": "https://instagram-reels-downloader-api.p.rapidapi.com/download",
                "host": "instagram-reels-downloader-api.p.rapidapi.com",
                "querystring": {"url": clean_url},
                "parser": self._parse_reels_downloader,
            },
            {
                "url": "https://instagram-looter2.p.rapidapi.com/post",
                "host": "instagram-looter2.p.rapidapi.com",
                "querystring": {"url": clean_url},
                "parser": self._parse_looter,
            },
            {
                "url": "https://instagram-scraper-stable-api.p.rapidapi.com/post_info",
                "host": "instagram-scraper-stable-api.p.rapidapi.com",
                "querystring": {"url": clean_url},
                "parser": self._parse_stable,
            },
        ]

    def _download_file(self, media_url: str, is_video: bool, width: int | None = None, height: int | None = None) -> MediaAsset:
        extension = ".mp4" if is_video else ".jpg"
        filepath = self.settings.download_dir / f"ig_{uuid.uuid4().hex[:10]}{extension}"
        response = requests.get(media_url, timeout=20)
        response.raise_for_status()
        with filepath.open("wb") as file:
            file.write(response.content)
        return MediaAsset(
            filepath=filepath,
            media_type=MediaType.VIDEO if is_video else MediaType.PHOTO,
            width=width,
            height=height,
            source_url=media_url,
        )

    def _parse_api_instagram(self, json_resp: dict[str, Any]) -> list[MediaAsset]:
        data = json_resp.get("data", json_resp)
        video_url = data.get("video_url")
        if video_url:
            return [self._download_file(video_url, is_video=True)]

        items = data.get("items") or data.get("medias") or data.get("carousel_media") or [data]
        return self._parse_items(items)

    def _parse_reels_downloader(self, json_resp: dict[str, Any]) -> list[MediaAsset]:
        if not json_resp.get("success"):
            raise DownloaderError("Instagram reels fallback returned failure.")
        assets = []
        for item in json_resp.get("data", {}).get("medias", []):
            if item.get("type") == "audio" or not item.get("url"):
                continue
            width, height = self._parse_resolution(item.get("resolution"))
            assets.append(self._download_file(item["url"], item.get("type") == "video", width, height))
        return assets

    def _parse_looter(self, json_resp: dict[str, Any]) -> list[MediaAsset]:
        data = json_resp.get("data", json_resp)
        items = data if isinstance(data, list) else data.get("items") or data.get("carousel_media") or data.get("children") or [data]
        return self._parse_items(items)

    def _parse_stable(self, json_resp: dict[str, Any]) -> list[MediaAsset]:
        data = json_resp.get("data", json_resp)
        video_url = data.get("video_url") or data.get("videoUrl")
        if not video_url:
            return []
        width = data.get("width") or data.get("dimensions", {}).get("width")
        height = data.get("height") or data.get("dimensions", {}).get("height")
        return [self._download_file(video_url, is_video=True, width=width, height=height)]

    def _parse_items(self, items: list[Any]) -> list[MediaAsset]:
        assets = []
        for item in items:
            if not isinstance(item, dict):
                continue
            media_url = self._extract_media_url(item)
            if not media_url:
                continue
            is_video = bool(item.get("is_video") or "video_versions" in item or ".mp4" in media_url.lower())
            width = item.get("width") or item.get("original_width")
            height = item.get("height") or item.get("original_height")
            assets.append(self._download_file(media_url, is_video, width, height))
        return assets

    def _extract_media_url(self, item: dict[str, Any]) -> str | None:
        if item.get("video_url"):
            return item["video_url"]
        if item.get("video_versions"):
            return item["video_versions"][0].get("url")
        if item.get("image_versions2"):
            return item["image_versions2"].get("candidates", [{}])[0].get("url")
        return item.get("url") or item.get("media") or item.get("display_url")

    def _parse_resolution(self, resolution: str | None) -> tuple[int | None, int | None]:
        if not resolution or "x" not in resolution:
            return None, None
        try:
            width, height = resolution.split("x", 1)
            return int(width), int(height)
        except ValueError:
            return None, None
