from __future__ import annotations

import json
import subprocess
from pathlib import Path


def get_video_dimensions(filepath: Path) -> tuple[int | None, int | None]:
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "json",
                str(filepath),
            ],
            capture_output=True,
            check=True,
            text=True,
        )
        streams = json.loads(result.stdout).get("streams") or []
        if not streams:
            return None, None
        return streams[0].get("width"), streams[0].get("height")
    except Exception:
        return None, None
