from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

from freevideodownloader.config import Settings
from freevideodownloader.domain import DownloadJob, QualityPreset
from freevideodownloader.domain.errors import ConfigurationError, UnsupportedUrlError


class SpotifyResolver:
    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        self._client = client

    def resolve(self, url: str) -> list[DownloadJob]:
        resource_type, resource_id = self._parse_url(url)
        if resource_type == "track":
            return [self._job_from_track(self.client.track(resource_id), "spotify")]
        if resource_type == "album":
            return self._resolve_album(resource_id)
        if resource_type == "playlist":
            return self._resolve_playlist(resource_id)
        raise UnsupportedUrlError(f"Unsupported Spotify link type: {resource_type}")

    @property
    def client(self) -> Any:
        if self._client is None:
            if not self.settings.spotify_client_id or not self.settings.spotify_client_secret:
                raise ConfigurationError("Spotify credentials are missing.")
            credentials = SpotifyClientCredentials(
                client_id=self.settings.spotify_client_id,
                client_secret=self.settings.spotify_client_secret,
            )
            self._client = spotipy.Spotify(client_credentials_manager=credentials)
        return self._client

    def _resolve_album(self, album_id: str) -> list[DownloadJob]:
        page = self.client.album_tracks(album_id, limit=50)
        tracks = list(page.get("items", []))
        while page.get("next"):
            page = self.client.next(page)
            tracks.extend(page.get("items", []))
        return [self._job_from_track(track, "spotify") for track in tracks if track]

    def _resolve_playlist(self, playlist_id: str) -> list[DownloadJob]:
        page = self.client.playlist_items(playlist_id, limit=50)
        jobs: list[DownloadJob] = []
        while True:
            for item in page.get("items", []):
                track = item.get("track") if isinstance(item, dict) else None
                if track and track.get("type") == "track":
                    jobs.append(self._job_from_track(track, "spotify"))
            if not page.get("next"):
                break
            page = self.client.next(page)
        return jobs

    def _job_from_track(self, track: dict[str, Any], source: str) -> DownloadJob:
        title = track.get("name") or "Unknown track"
        artists = ", ".join(artist.get("name", "") for artist in track.get("artists", []) if artist.get("name"))
        album = track.get("album", {}).get("name", "")
        query_parts = [artists, title, album, "audio"]
        query = " - ".join(part for part in query_parts if part)
        return DownloadJob(
            url=f"ytsearch1:{query}",
            quality=QualityPreset.AUDIO_MP3,
            title=f"{artists} - {title}" if artists else title,
            source=source,
        )

    def _parse_url(self, url: str) -> tuple[str, str]:
        parts = [part for part in urlparse(url).path.split("/") if part]
        if len(parts) < 2:
            raise UnsupportedUrlError("Spotify URL is missing a resource id.")
        return parts[0], parts[1]
