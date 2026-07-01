from freevideodownloader.config import get_settings

_SETTINGS = get_settings()

BOT_TOKEN = _SETTINGS.bot_token
DOWNLOAD_DIR = str(_SETTINGS.download_dir)
SPOTIFY_CLIENT_ID = _SETTINGS.spotify_client_id
SPOTIFY_CLIENT_SECRET = _SETTINGS.spotify_client_secret
RAPIDAPI_KEY = _SETTINGS.rapidapi_key
COOKIE_BROWSER = _SETTINGS.cookie_browser
