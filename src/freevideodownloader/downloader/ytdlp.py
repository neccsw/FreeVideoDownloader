from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

import requests
import yt_dlp

from freevideodownloader.config import Settings
from freevideodownloader.domain import MediaAsset, MediaBundle, MediaType, QualityPreset


ProgressHook = Callable[[dict[str, Any]], None]


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
AUDIO_EXTENSIONS = {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".opus", ".wav", ".webm"}


def build_ytdlp_options(
    settings: Settings,
    quality: QualityPreset,
    progress_hook: ProgressHook | None = None,
    allow_playlist: bool = False,
) -> dict[str, Any]:
    settings.download_dir.mkdir(parents=True, exist_ok=True)

    options: dict[str, Any] = {
        "remote_components": ["ejs:github"],
        "outtmpl": str(settings.download_dir / "%(title).180B [%(id)s].%(ext)s"),
        "quiet": True,
        "noplaylist": not allow_playlist,
        "windowsfilenames": True,
        "ignoreerrors": allow_playlist,
    }

    if settings.cookie_browser:
        options["cookiesfrombrowser"] = (settings.cookie_browser,)

    if progress_hook:
        options["progress_hooks"] = [progress_hook]

    if quality == QualityPreset.AUDIO_MP3:
        options.update(
            {
                "format": "bestaudio/best",
                "writethumbnail": True,
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    },
                    {
                        "key": "EmbedThumbnail",
                        "already_have_thumbnail": False,
                    },
                ],
            }
        )
    else:
        height = {
            QualityPreset.P1080: 1080,
            QualityPreset.P720: 720,
            QualityPreset.P480: 480,
        }.get(quality)
        if height:
            options["format"] = f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best"
        else:
            options["format"] = "bestvideo*+bestaudio/best"
        options["merge_output_format"] = "mp4"

    return options


class YtDlpDownloader:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def download(
        self,
        url: str,
        quality: QualityPreset,
        progress_hook: ProgressHook | None = None,
        allow_playlist: bool = False,
    ) -> MediaBundle:
        options = build_ytdlp_options(self.settings, quality, progress_hook, allow_playlist)
        with yt_dlp.YoutubeDL(options) as ydl:
            try:
                info = ydl.extract_info(url, download=True)
            except yt_dlp.utils.DownloadError as exc:
                if "No video formats found" in str(exc):
                    return self._thumbnail_fallback(url)
                raise

            assets = self._assets_from_info(ydl, info, quality)
            return MediaBundle(
                assets=assets,
                title=(info or {}).get("title", "") if isinstance(info, dict) else "",
                source=url,
            )

    def _assets_from_info(self, ydl: yt_dlp.YoutubeDL, info: dict[str, Any] | None, quality: QualityPreset) -> list[MediaAsset]:
        if not info:
            return []

        if info.get("_type") == "playlist" or "entries" in info:
            assets: list[MediaAsset] = []
            for entry in info.get("entries") or []:
                assets.extend(self._assets_from_info(ydl, entry, quality))
            return assets

        filepath = self._resolved_filepath(ydl, info, quality)
        if not filepath or not filepath.exists():
            return []

        return [
            MediaAsset(
                filepath=filepath,
                media_type=self._media_type(filepath, quality),
                title=info.get("title", ""),
                duration=int(info.get("duration") or 0),
                width=info.get("width"),
                height=info.get("height"),
                source_url=info.get("webpage_url") or info.get("original_url") or "",
            )
        ]

    def _resolved_filepath(self, ydl: yt_dlp.YoutubeDL, info: dict[str, Any], quality: QualityPreset) -> Path | None:
        requested = info.get("requested_downloads") or []
        for item in reversed(requested):
            filepath = item.get("filepath") or item.get("_filename")
            if filepath and Path(filepath).exists():
                return Path(filepath)

        prepared = Path(ydl.prepare_filename(info))
        if quality == QualityPreset.AUDIO_MP3:
            mp3_path = prepared.with_suffix(".mp3")
            if mp3_path.exists():
                return mp3_path

        if prepared.exists():
            return prepared

        stem = prepared.with_suffix("")
        for candidate in prepared.parent.glob("*"):
            if candidate.exists():
                try:
                    if candidate.with_suffix("") == stem:
                        return candidate
                except ValueError:
                    continue
        return None

    def _media_type(self, filepath: Path, quality: QualityPreset) -> MediaType:
        suffix = filepath.suffix.lower()
        if quality == QualityPreset.AUDIO_MP3 or suffix in AUDIO_EXTENSIONS and suffix != ".webm":
            return MediaType.AUDIO
        if suffix in IMAGE_EXTENSIONS:
            return MediaType.PHOTO
        return MediaType.VIDEO

    def _thumbnail_fallback(self, url: str) -> MediaBundle:
        options = {"quiet": True}
        if self.settings.cookie_browser:
            options["cookiesfrombrowser"] = (self.settings.cookie_browser,)

        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=False)
        thumbnails = info.get("thumbnails") or []
        if not thumbnails:
            raise yt_dlp.utils.DownloadError("No video formats or thumbnails found.")

        thumbnail_url = thumbnails[-1]["url"]
        title = _safe_filename(info.get("title") or "photo")
        filepath = self.settings.download_dir / f"{title}.jpg"
        response = requests.get(thumbnail_url, timeout=20)
        response.raise_for_status()
        with filepath.open("wb") as file:
            file.write(response.content)

        return MediaBundle(
            assets=[
                MediaAsset(
                    filepath=filepath,
                    media_type=MediaType.PHOTO,
                    title=info.get("title", ""),
                    source_url=url,
                )
            ],
            title=info.get("title", ""),
            source=url,
        )


def _safe_filename(value: str) -> str:
    cleaned = re.sub(r"[^\w .-]+", "_", value, flags=re.ASCII).strip()
    return cleaned[:160] or "media"
