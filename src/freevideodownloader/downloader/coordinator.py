from __future__ import annotations

from freevideodownloader.config import Settings, get_settings
from freevideodownloader.domain import DownloadJob, MediaBundle, QualityPreset, ServiceKind
from freevideodownloader.domain.errors import DownloadAborted, DownloaderError
from freevideodownloader.services.apple_music import AppleMusicResolver
from freevideodownloader.services.instagram import InstagramRapidApiFallback
from freevideodownloader.services.router import classify_url
from freevideodownloader.services.spotify import SpotifyResolver

from .ytdlp import ProgressHook, YtDlpDownloader


class DownloadCoordinator:
    def __init__(
        self,
        settings: Settings | None = None,
        ytdlp_downloader: YtDlpDownloader | None = None,
        spotify_resolver: SpotifyResolver | None = None,
        apple_music_resolver: AppleMusicResolver | None = None,
        instagram_fallback: InstagramRapidApiFallback | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.ytdlp_downloader = ytdlp_downloader or YtDlpDownloader(self.settings)
        self.spotify_resolver = spotify_resolver or SpotifyResolver(self.settings)
        self.apple_music_resolver = apple_music_resolver or AppleMusicResolver()
        self.instagram_fallback = instagram_fallback or InstagramRapidApiFallback(self.settings)

    def handle_url(
        self,
        url: str,
        selection: QualityPreset = QualityPreset.BEST,
        progress_hook: ProgressHook | None = None,
    ) -> MediaBundle:
        service = classify_url(url)

        if service == ServiceKind.SPOTIFY:
            return self._download_jobs(self.spotify_resolver.resolve(url), progress_hook)

        if service == ServiceKind.APPLE_MUSIC:
            return self._download_jobs(self.apple_music_resolver.resolve(url), progress_hook)

        if service == ServiceKind.YOUTUBE_MUSIC:
            return self.ytdlp_downloader.download(url, QualityPreset.AUDIO_MP3, progress_hook, allow_playlist=True)

        if service == ServiceKind.INSTAGRAM:
            try:
                return self.ytdlp_downloader.download(url, selection, progress_hook, allow_playlist=True)
            except DownloadAborted:
                raise
            except Exception:
                if not self.settings.rapidapi_key:
                    raise
                return self.instagram_fallback.download(url)

        allow_playlist = service in {ServiceKind.YOUTUBE, ServiceKind.TIKTOK}
        return self.ytdlp_downloader.download(url, selection, progress_hook, allow_playlist=allow_playlist)

    def _download_jobs(self, jobs: list[DownloadJob], progress_hook: ProgressHook | None) -> MediaBundle:
        if not jobs:
            raise DownloaderError("No downloadable tracks were resolved.")

        bundle = MediaBundle(source=jobs[0].source if jobs else "")
        errors: list[str] = []

        for job in jobs:
            try:
                bundle.extend(self.ytdlp_downloader.download(job.url, job.quality, progress_hook, allow_playlist=False))
            except DownloadAborted:
                raise
            except Exception as exc:
                errors.append(str(exc))

        if bundle.is_empty:
            detail = errors[-1] if errors else "No matching downloadable media found."
            raise DownloaderError(detail)

        return bundle
