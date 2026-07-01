import tempfile
import unittest
from pathlib import Path

from freevideodownloader.bot import build_application
from freevideodownloader.config import Settings


class AppFactoryTests(unittest.TestCase):
    def test_builds_telegram_application_without_polling(self):
        settings = Settings(bot_token="123456:ABCDEF", download_dir=Path(tempfile.mkdtemp()))
        app = build_application(settings)

        self.assertIsNotNone(app.bot)
