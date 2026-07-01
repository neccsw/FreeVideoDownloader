import tempfile
import unittest
from pathlib import Path

from freevideodownloader.config import Settings
from freevideodownloader.domain import QualityPreset
from freevideodownloader.downloader import build_ytdlp_options


class YtDlpOptionsTests(unittest.TestCase):
    def settings(self):
        return Settings(bot_token=None, download_dir=Path(tempfile.mkdtemp()), cookie_browser="firefox")

    def test_video_quality_presets_build_format_filters(self):
        cases = {
            QualityPreset.BEST: "bestvideo*+bestaudio/best",
            QualityPreset.P1080: "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
            QualityPreset.P720: "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
            QualityPreset.P480: "bestvideo[height<=480]+bestaudio/best[height<=480]/best",
        }
        for preset, expected_format in cases.items():
            with self.subTest(preset=preset):
                options = build_ytdlp_options(self.settings(), preset, allow_playlist=True)
                self.assertEqual(options["format"], expected_format)
                self.assertEqual(options["merge_output_format"], "mp4")
                self.assertFalse(options["noplaylist"])
                self.assertEqual(options["cookiesfrombrowser"], ("firefox",))

    def test_audio_preset_extracts_mp3(self):
        options = build_ytdlp_options(self.settings(), QualityPreset.AUDIO_MP3)
        self.assertEqual(options["format"], "bestaudio/best")
        self.assertTrue(options["writethumbnail"])
        self.assertEqual(options["postprocessors"][0]["key"], "FFmpegExtractAudio")
        self.assertEqual(options["postprocessors"][0]["preferredcodec"], "mp3")
