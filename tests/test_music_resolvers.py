import unittest

from freevideodownloader.config import Settings
from freevideodownloader.domain import QualityPreset
from freevideodownloader.services.apple_music import AppleMusicResolver
from freevideodownloader.services.spotify import SpotifyResolver


class FakeSpotifyClient:
    def track(self, track_id):
        return {
            "name": "Track Name",
            "artists": [{"name": "Artist"}],
            "album": {"name": "Album"},
            "type": "track",
        }

    def album_tracks(self, album_id, limit=50):
        return {
            "items": [
                {"name": "One", "artists": [{"name": "Artist"}], "type": "track"},
                {"name": "Two", "artists": [{"name": "Artist"}], "type": "track"},
            ],
            "next": None,
        }

    def playlist_items(self, playlist_id, limit=50):
        return {
            "items": [
                {"track": {"name": "P One", "artists": [{"name": "Artist"}], "type": "track"}},
                {"track": {"type": "episode", "name": "Skip me"}},
            ],
            "next": None,
        }

    def next(self, page):
        return {"items": [], "next": None}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeAppleSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append((url, params, timeout))
        if params.get("entity") == "song":
            return FakeResponse(
                {
                    "results": [
                        {"wrapperType": "collection", "collectionName": "Album"},
                        {"wrapperType": "track", "kind": "song", "artistName": "Artist", "trackName": "Song"},
                    ]
                }
            )
        return FakeResponse(
            {
                "results": [
                    {
                        "wrapperType": "track",
                        "kind": "song",
                        "artistName": "Artist",
                        "trackName": "Track",
                        "collectionName": "Album",
                    }
                ]
            }
        )


class MusicResolverTests(unittest.TestCase):
    def test_spotify_track_album_and_playlist_resolve_to_youtube_audio_jobs(self):
        resolver = SpotifyResolver(
            Settings(bot_token=None, download_dir="downloads", spotify_client_id="id", spotify_client_secret="secret"),
            client=FakeSpotifyClient(),
        )

        track_jobs = resolver.resolve("https://open.spotify.com/track/abc")
        album_jobs = resolver.resolve("https://open.spotify.com/album/abc")
        playlist_jobs = resolver.resolve("https://open.spotify.com/playlist/abc")

        self.assertEqual(track_jobs[0].quality, QualityPreset.AUDIO_MP3)
        self.assertTrue(track_jobs[0].url.startswith("ytsearch1:Artist - Track Name"))
        self.assertEqual(len(album_jobs), 2)
        self.assertEqual(len(playlist_jobs), 1)

    def test_apple_track_and_album_resolve_to_youtube_audio_jobs(self):
        session = FakeAppleSession()
        resolver = AppleMusicResolver(session=session)

        track_jobs = resolver.resolve("https://music.apple.com/us/album/album/123?i=456")
        album_jobs = resolver.resolve("https://music.apple.com/us/album/album/123")

        self.assertEqual(track_jobs[0].quality, QualityPreset.AUDIO_MP3)
        self.assertTrue(track_jobs[0].url.startswith("ytsearch1:Artist - Track"))
        self.assertEqual(len(album_jobs), 1)
        self.assertEqual(session.calls[1][1]["entity"], "song")
