import unittest

from freevideodownloader.domain import ServiceKind
from freevideodownloader.services import classify_url


class RoutingTests(unittest.TestCase):
    def test_classifies_supported_services(self):
        cases = {
            "https://www.youtube.com/watch?v=abc": ServiceKind.YOUTUBE,
            "https://youtu.be/abc": ServiceKind.YOUTUBE,
            "https://music.youtube.com/watch?v=abc": ServiceKind.YOUTUBE_MUSIC,
            "https://www.instagram.com/reel/abc/": ServiceKind.INSTAGRAM,
            "https://www.tiktok.com/@user/video/123": ServiceKind.TIKTOK,
            "https://open.spotify.com/track/123": ServiceKind.SPOTIFY,
            "https://music.apple.com/us/album/x/123?i=456": ServiceKind.APPLE_MUSIC,
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                self.assertEqual(classify_url(url), expected)

    def test_unknown_url_is_generic(self):
        self.assertEqual(classify_url("https://example.com/video"), ServiceKind.GENERIC)
