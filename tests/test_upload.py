import tempfile
import unittest
from pathlib import Path

from freevideodownloader.bot.upload import chunk_groupable_assets
from freevideodownloader.domain import MediaAsset, MediaType


class UploadTests(unittest.TestCase):
    def test_groupable_media_is_chunked_for_telegram_media_groups(self):
        temp_dir = Path(tempfile.mkdtemp())
        assets = [
            MediaAsset(filepath=temp_dir / f"{index}.jpg", media_type=MediaType.PHOTO)
            for index in range(23)
        ]

        chunks = chunk_groupable_assets(assets)

        self.assertEqual([len(chunk) for chunk in chunks], [10, 10, 3])

    def test_audio_assets_are_not_media_grouped(self):
        temp_dir = Path(tempfile.mkdtemp())
        assets = [
            MediaAsset(filepath=temp_dir / "track.mp3", media_type=MediaType.AUDIO),
            MediaAsset(filepath=temp_dir / "photo.jpg", media_type=MediaType.PHOTO),
        ]

        chunks = chunk_groupable_assets(assets)

        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0][0].media_type, MediaType.PHOTO)
