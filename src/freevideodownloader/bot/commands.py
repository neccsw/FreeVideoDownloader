from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Send a YouTube, TikTok, Instagram, Spotify, or Apple Music link and I will fetch the media."
    )
