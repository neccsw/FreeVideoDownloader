from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


class QualityPreset(StrEnum):
    BEST = "best"
    P1080 = "1080p"
    P720 = "720p"
    P480 = "480p"
    AUDIO_MP3 = "audio_mp3"

    @classmethod
    def from_callback(cls, value: str) -> "QualityPreset":
        legacy = {
            "audio": cls.AUDIO_MP3,
            "data_saver": cls.P480,
        }
        if value in legacy:
            return legacy[value]
        return cls(value)

    @property
    def is_audio(self) -> bool:
        return self == self.AUDIO_MP3


class MediaType(StrEnum):
    AUDIO = "audio"
    PHOTO = "photo"
    VIDEO = "video"


class ServiceKind(StrEnum):
    APPLE_MUSIC = "apple_music"
    GENERIC = "generic"
    INSTAGRAM = "instagram"
    SPOTIFY = "spotify"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    YOUTUBE_MUSIC = "youtube_music"


@dataclass(frozen=True)
class DownloadRequest:
    url: str
    quality: QualityPreset = QualityPreset.BEST


@dataclass(frozen=True)
class DownloadJob:
    url: str
    quality: QualityPreset
    title: str = ""
    source: str = ""


@dataclass
class MediaAsset:
    filepath: Path
    media_type: MediaType
    title: str = ""
    duration: int = 0
    width: int | None = None
    height: int | None = None
    source_url: str = ""

    @property
    def suffix(self) -> str:
        return self.filepath.suffix.lower()


@dataclass
class MediaBundle:
    assets: list[MediaAsset] = field(default_factory=list)
    title: str = ""
    source: str = ""

    def extend(self, other: "MediaBundle") -> None:
        self.assets.extend(other.assets)
        if not self.title:
            self.title = other.title
        if not self.source:
            self.source = other.source

    def cleanup(self) -> None:
        for asset in self.assets:
            try:
                asset.filepath.unlink(missing_ok=True)
            except OSError:
                pass

    @property
    def is_empty(self) -> bool:
        return not self.assets
