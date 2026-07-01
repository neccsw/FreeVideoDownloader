from __future__ import annotations

import asyncio
import time
from typing import Any, Callable

from telegram.ext import ContextTypes

from freevideodownloader.domain.errors import DownloadAborted

from .keyboards import cancel_keyboard


def create_progress_hook(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    message_id: int,
    is_aborted: Callable[[int], bool],
) -> Callable[[dict[str, Any]], None]:
    loop = asyncio.get_running_loop()
    last_edit_time = 0.0

    async def edit_progress_message(percent_str: str) -> None:
        nonlocal last_edit_time
        now = time.time()
        if now - last_edit_time <= 5:
            return

        last_edit_time = now
        if is_aborted(message_id):
            return

        try:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=f"Downloading: {percent_str}",
                reply_markup=cancel_keyboard(message_id),
            )
        except Exception:
            pass

    def sync_progress_hook(data: dict[str, Any]) -> None:
        if is_aborted(message_id):
            raise DownloadAborted("Download cancelled by user.")

        if data.get("status") != "downloading":
            return

        downloaded = data.get("downloaded_bytes") or 0
        total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
        if total > 0:
            percent = f"{downloaded / total * 100:.1f}%"
            asyncio.run_coroutine_threadsafe(edit_progress_message(percent), loop)

    return sync_progress_hook
