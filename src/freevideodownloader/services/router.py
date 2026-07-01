from __future__ import annotations

from urllib.parse import urlparse

from freevideodownloader.domain import ServiceKind


def classify_url(url: str) -> ServiceKind:
    host = urlparse(url).netloc.lower()
    host = host.removeprefix("www.")

    if host in {"youtu.be", "youtube.com", "m.youtube.com"} or host.endswith(".youtube.com"):
        if host == "music.youtube.com":
            return ServiceKind.YOUTUBE_MUSIC
        return ServiceKind.YOUTUBE

    if host in {"open.spotify.com", "spotify.com"} or host.endswith(".spotify.com"):
        return ServiceKind.SPOTIFY

    if host in {"music.apple.com", "itunes.apple.com"} or host.endswith(".music.apple.com"):
        return ServiceKind.APPLE_MUSIC

    if host in {"instagram.com", "instagr.am"} or host.endswith(".instagram.com"):
        return ServiceKind.INSTAGRAM

    if host in {"tiktok.com", "vm.tiktok.com", "vt.tiktok.com"} or host.endswith(".tiktok.com"):
        return ServiceKind.TIKTOK

    return ServiceKind.GENERIC
