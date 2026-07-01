from __future__ import annotations

from collections.abc import Iterable
from typing import BinaryIO

from telegram import Bot, InputMediaPhoto, InputMediaVideo

from freevideodownloader.domain import MediaAsset, MediaBundle, MediaType

from .video_info import get_video_dimensions

MEDIA_GROUP_SIZE = 10


def chunk_groupable_assets(assets: Iterable[MediaAsset], size: int = MEDIA_GROUP_SIZE) -> list[list[MediaAsset]]:
    groupable = [asset for asset in assets if asset.media_type in {MediaType.PHOTO, MediaType.VIDEO}]
    return [groupable[index : index + size] for index in range(0, len(groupable), size)]


async def upload_bundle(bot: Bot, chat_id: int, bundle: MediaBundle) -> None:
    groupable = [asset for asset in bundle.assets if asset.media_type in {MediaType.PHOTO, MediaType.VIDEO}]
    audio_assets = [asset for asset in bundle.assets if asset.media_type == MediaType.AUDIO]

    if len(bundle.assets) == 1:
        await upload_single_asset(bot, chat_id, bundle.assets[0])
        return

    for chunk in chunk_groupable_assets(groupable):
        if len(chunk) == 1:
            await upload_single_asset(bot, chat_id, chunk[0])
        else:
            await upload_media_group(bot, chat_id, chunk)

    for asset in audio_assets:
        await upload_single_asset(bot, chat_id, asset)


async def upload_media_group(bot: Bot, chat_id: int, assets: list[MediaAsset]) -> None:
    files: list[BinaryIO] = []
    try:
        media = []
        for asset in assets:
            file = asset.filepath.open("rb")
            files.append(file)
            if asset.media_type == MediaType.PHOTO:
                media.append(InputMediaPhoto(media=file))
            else:
                media.append(InputMediaVideo(media=file, supports_streaming=True))
        await bot.send_media_group(chat_id=chat_id, media=media, read_timeout=300, write_timeout=300)
    finally:
        for file in files:
            file.close()


async def upload_single_asset(bot: Bot, chat_id: int, asset: MediaAsset) -> None:
    with asset.filepath.open("rb") as media_file:
        if asset.media_type == MediaType.AUDIO:
            await bot.send_audio(
                chat_id=chat_id,
                audio=media_file,
                duration=asset.duration or 0,
                read_timeout=300,
                write_timeout=300,
            )
        elif asset.media_type == MediaType.PHOTO:
            await bot.send_photo(
                chat_id=chat_id,
                photo=media_file,
                read_timeout=300,
                write_timeout=300,
            )
        else:
            width = asset.width
            height = asset.height
            if not width or not height:
                width, height = get_video_dimensions(asset.filepath)

            kwargs = {
                "chat_id": chat_id,
                "video": media_file,
                "supports_streaming": True,
                "read_timeout": 300,
                "write_timeout": 300,
            }
            if width and height:
                kwargs["width"] = width
                kwargs["height"] = height
            if asset.duration:
                kwargs["duration"] = asset.duration
            await bot.send_video(**kwargs)
