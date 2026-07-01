from __future__ import annotations

import asyncio
import uuid

from telegram import Update
from telegram.ext import ContextTypes

from freevideodownloader.domain import QualityPreset, ServiceKind
from freevideodownloader.services import classify_url

from .keyboards import quality_keyboard
from .tasks import queue_download


async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    url = (update.message.text or "").strip()
    if not url.startswith(("http://", "https://")):
        await update.message.reply_text("Please send a valid URL starting with http or https.")
        return

    service = classify_url(url)
    if service in {ServiceKind.SPOTIFY, ServiceKind.APPLE_MUSIC, ServiceKind.YOUTUBE_MUSIC}:
        status_msg = await update.message.reply_text("Music link detected. Resolving audio...")
        asyncio.create_task(
            queue_download(context, update.message.chat_id, status_msg.message_id, url, QualityPreset.AUDIO_MP3)
        )
        return

    url_id = uuid.uuid4().hex[:8]
    context.user_data.setdefault("urls", {})[url_id] = url
    await update.message.reply_text("Choose the download format:", reply_markup=quality_keyboard(url_id))
