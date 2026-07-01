class DownloaderError(Exception):
    """Base error for user-visible downloader failures."""


class ConfigurationError(DownloaderError):
    """Required service configuration is missing."""


class DownloadAborted(DownloaderError):
    """The user cancelled an in-progress download."""


class UnsupportedUrlError(DownloaderError):
    """The URL cannot be handled by the current service layer."""
