from __future__ import annotations

import asyncio

from telegram import Update
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from freevideodownloader.domain import QualityPreset

from .state import trigger_abort
from .tasks import queue_download


async def handle_format_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    try:
        await query.answer()
    except BadRequest as exc:
        if "Query is too old" not in str(exc) and "query id is invalid" not in str(exc):
            raise

    if query.data.startswith("cancel|"):
        message_id = int(query.data.split("|", 1)[1])
        trigger_abort(message_id)
        try:
            await query.edit_message_text("Download cancelled.")
        except BadRequest:
            pass
        return

    try:
        action, quality_value, url_id = query.data.split("|", 2)
    except ValueError:
        await query.edit_message_text("Old button format. Please send the link again.")
        return

    if action != "download":
        await query.edit_message_text("Unknown action. Please send the link again.")
        return

    url = context.user_data.get("urls", {}).pop(url_id, None)
    if not url:
        await query.edit_message_text("Session expired. Please send the link again.")
        return

    try:
        quality = QualityPreset.from_callback(quality_value)
    except ValueError:
        await query.edit_message_text("Unknown format. Please send the link again.")
        return

    status_msg = await query.edit_message_text("Preparing request...")
    asyncio.create_task(queue_download(context, query.message.chat_id, status_msg.message_id, url, quality))
