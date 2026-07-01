from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from freevideodownloader.domain import QualityPreset


QUALITY_LABELS = {
    QualityPreset.BEST: "Best",
    QualityPreset.P1080: "1080p",
    QualityPreset.P720: "720p",
    QualityPreset.P480: "480p",
    QualityPreset.AUDIO_MP3: "MP3",
}


def quality_keyboard(url_id: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("Best quality", callback_data=f"download|{QualityPreset.BEST.value}|{url_id}")],
        [
            InlineKeyboardButton("1080p", callback_data=f"download|{QualityPreset.P1080.value}|{url_id}"),
            InlineKeyboardButton("720p", callback_data=f"download|{QualityPreset.P720.value}|{url_id}"),
            InlineKeyboardButton("480p", callback_data=f"download|{QualityPreset.P480.value}|{url_id}"),
        ],
        [InlineKeyboardButton("Audio MP3", callback_data=f"download|{QualityPreset.AUDIO_MP3.value}|{url_id}")],
    ]
    return InlineKeyboardMarkup(rows)


def cancel_keyboard(message_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data=f"cancel|{message_id}")]])
