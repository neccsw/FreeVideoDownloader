from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    bot_token: str | None
    download_dir: Path
    spotify_client_id: str | None = None
    spotify_client_secret: str | None = None
    rapidapi_key: str | None = None
    cookie_browser: str | None = "safari"
    max_concurrent_downloads: int = 5

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()

        root_dir = Path(__file__).resolve().parents[2]
        download_dir = Path(os.getenv("DOWNLOAD_DIR", root_dir / "downloads"))
        cookie_browser = os.getenv("COOKIE_BROWSER", "safari").strip() or None

        return cls(
            bot_token=os.getenv("BOT_TOKEN"),
            download_dir=download_dir,
            spotify_client_id=os.getenv("SPOTIFY_CLIENT_ID"),
            spotify_client_secret=os.getenv("SPOTIFY_CLIENT_SECRET"),
            rapidapi_key=os.getenv("RAPIDAPI_KEY"),
            cookie_browser=cookie_browser,
            max_concurrent_downloads=int(os.getenv("MAX_CONCURRENT_DOWNLOADS", "5")),
        )

    def require_bot_token(self) -> str:
        if not self.bot_token:
            raise ValueError("No BOT_TOKEN found. Make sure it is set in your .env file.")
        return self.bot_token


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
