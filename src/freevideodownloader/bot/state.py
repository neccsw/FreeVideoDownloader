from __future__ import annotations

ABORT_FLAGS: dict[int, bool] = {}


def trigger_abort(message_id: int) -> None:
    ABORT_FLAGS[message_id] = True


def clear_abort(message_id: int) -> None:
    ABORT_FLAGS.pop(message_id, None)


def is_aborted(message_id: int) -> bool:
    return ABORT_FLAGS.get(message_id, False)


def register_download(message_id: int) -> None:
    ABORT_FLAGS[message_id] = False
