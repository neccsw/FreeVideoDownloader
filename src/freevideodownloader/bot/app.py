from __future__ import annotations

from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters

from freevideodownloader.config import Settings, get_settings

from .callbacks import handle_format_selection
from .commands import start
from .messages import handle_url


def build_application(settings: Settings | None = None) -> Application:
    settings = settings or get_settings()
    app = Application.builder().token(settings.require_bot_token()).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))
    app.add_handler(CallbackQueryHandler(handle_format_selection))
    return app
