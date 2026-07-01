import tempfile
import unittest
from pathlib import Path

from freevideodownloader.config import Settings
from freevideodownloader.domain import QualityPreset
from freevideodownloader.downloader import DownloadCoordinator


class FailingDownloader:
    def download(self, url, quality, progress_hook=None, allow_playlist=False):
        raise RuntimeError("yt-dlp failed")


class UnexpectedFallback:
    def download(self, url):
        raise AssertionError("fallback should not run without RAPIDAPI_KEY")


class CoordinatorTests(unittest.TestCase):
    def test_instagram_fallback_is_only_used_when_rapidapi_key_exists(self):
        coordinator = DownloadCoordinator(
            settings=Settings(bot_token=None, download_dir=Path(tempfile.mkdtemp()), rapidapi_key=None),
            ytdlp_downloader=FailingDownloader(),
            instagram_fallback=UnexpectedFallback(),
        )

        with self.assertRaisesRegex(RuntimeError, "yt-dlp failed"):
            coordinator.handle_url("https://www.instagram.com/reel/abc/", QualityPreset.BEST)
