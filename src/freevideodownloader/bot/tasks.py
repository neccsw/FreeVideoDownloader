from __future__ import annotations

import asyncio
import logging

from telegram.ext import ContextTypes

from freevideodownloader.config import get_settings
from freevideodownloader.domain import QualityPreset
from freevideodownloader.domain.errors import DownloadAborted
from freevideodownloader.downloader import DownloadCoordinator

from .keyboards import cancel_keyboard
from .progress import create_progress_hook
from .state import clear_abort, is_aborted, register_download
from .upload import upload_bundle

LOGGER = logging.getLogger(__name__)
_download_semaphore: asyncio.Semaphore | None = None


async def queue_download(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    message_id: int,
    url: str,
    quality: QualityPreset,
) -> None:
    await context.bot.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text="Added to queue. Waiting for an open slot...",
        reply_markup=cancel_keyboard(message_id),
    )
    await execute_download(context, chat_id, message_id, url, quality)


async def execute_download(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    message_id: int,
    url: str,
    quality: QualityPreset,
) -> None:
    global _download_semaphore
    settings = get_settings()
    if _download_semaphore is None:
        _download_semaphore = asyncio.Semaphore(settings.max_concurrent_downloads)

    register_download(message_id)
    bundle = None
    try:
        async with _download_semaphore:
            if is_aborted(message_id):
                raise DownloadAborted("Download cancelled by user.")

            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text="Processing link...",
                reply_markup=cancel_keyboard(message_id),
            )

            progress_hook = create_progress_hook(context, chat_id, message_id, is_aborted)
            coordinator = DownloadCoordinator(settings=settings)
            bundle = await asyncio.to_thread(coordinator.handle_url, url, quality, progress_hook)

            if is_aborted(message_id):
                raise DownloadAborted("Download cancelled by user.")

            if bundle.is_empty:
                raise RuntimeError("No downloadable media was found.")

            await context.bot.edit_message_text(chat_id=chat_id, message_id=message_id, text="Uploading to Telegram...")
            await upload_bundle(context.bot, chat_id, bundle)
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)

    except DownloadAborted:
        try:
            await context.bot.edit_message_text(chat_id=chat_id, message_id=message_id, text="Download cancelled.")
        except Exception:
            pass
    except Exception as exc:
        LOGGER.exception("Download failed")
        try:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=f"Failed.\nError details: {str(exc)[:180]}",
            )
        except Exception:
            pass
    finally:
        if bundle is not None:
            bundle.cleanup()
        clear_abort(message_id)
