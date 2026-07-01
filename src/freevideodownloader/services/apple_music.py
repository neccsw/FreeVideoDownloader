from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import requests

from freevideodownloader.domain import DownloadJob, QualityPreset
from freevideodownloader.domain.errors import UnsupportedUrlError


class AppleMusicResolver:
    LOOKUP_URL = "https://itunes.apple.com/lookup"

    def __init__(self, session: requests.Session | None = None) -> None:
        self.session = session or requests.Session()

    def resolve(self, url: str) -> list[DownloadJob]:
        parsed = urlparse(url)
        if "/playlist/" in parsed.path:
            raise UnsupportedUrlError("Apple Music playlists are not supported in v1.")

        query = parse_qs(parsed.query)
        track_id = query.get("i", [None])[0]
        if track_id:
            return [self._job_from_track(self._lookup_track(track_id), "apple_music")]

        parts = [part for part in parsed.path.split("/") if part]
        resource_id = self._last_numeric_part(parts)
        if not resource_id:
            raise UnsupportedUrlError("Apple Music URL is missing a catalog id.")

        if "/album/" in parsed.path:
            return self._resolve_album(resource_id)

        return [self._job_from_track(self._lookup_track(resource_id), "apple_music")]

    def _resolve_album(self, album_id: str) -> list[DownloadJob]:
        data = self._lookup(album_id, entity="song")
        results = data.get("results", [])
        tracks = [result for result in results if result.get("wrapperType") == "track" and result.get("kind") == "song"]
        return [self._job_from_track(track, "apple_music") for track in tracks]

    def _lookup_track(self, track_id: str) -> dict[str, Any]:
        data = self._lookup(track_id)
        for result in data.get("results", []):
            if result.get("wrapperType") == "track":
                return result
        raise UnsupportedUrlError("Apple Music track metadata was not found.")

    def _lookup(self, resource_id: str, entity: str | None = None) -> dict[str, Any]:
        params: dict[str, str] = {"id": resource_id}
        if entity:
            params["entity"] = entity
        response = self.session.get(self.LOOKUP_URL, params=params, timeout=15)
        response.raise_for_status()
        return response.json()

    def _job_from_track(self, track: dict[str, Any], source: str) -> DownloadJob:
        artist = track.get("artistName", "")
        title = track.get("trackName") or "Unknown track"
        album = track.get("collectionName", "")
        query = " - ".join(part for part in [artist, title, album, "audio"] if part)
        return DownloadJob(
            url=f"ytsearch1:{query}",
            quality=QualityPreset.AUDIO_MP3,
            title=f"{artist} - {title}" if artist else title,
            source=source,
        )

    def _last_numeric_part(self, parts: list[str]) -> str | None:
        for part in reversed(parts):
            if part.isdigit():
                return part
        return None
