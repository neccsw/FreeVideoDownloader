# FreeVideoDownloader

Telegram bot for downloading public media links through a layered downloader pipeline.

## Structure

- `freevideodownloader/bot`: Telegram handlers, keyboards, progress, upload, and app factory.
- `freevideodownloader/domain`: shared request, media, quality, and service models.
- `freevideodownloader/services`: URL classification and Spotify, Apple Music, Instagram fallback resolvers.
- `freevideodownloader/downloader`: coordinator and `yt-dlp` integration.

Spotify and Apple Music links are resolved to metadata, then matched through YouTube/YouTube Music search for audio download. They are not downloaded directly from Spotify or Apple Music.

## Environment

- `BOT_TOKEN`: Telegram bot token.
- `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`: required only for Spotify links.
- `RAPIDAPI_KEY`: optional Instagram fallback when `yt-dlp` cannot extract public Instagram media.
- `COOKIE_BROWSER`: optional browser name for `yt-dlp` cookies, defaults to `safari`.
- `DOWNLOAD_DIR`: optional output directory, defaults to `downloads/`.

## Run

```bash
PYTHONPATH=src uv run python src/main.py
```

## Test

```bash
PYTHONPATH=src uv run python -m unittest discover -s tests
```
