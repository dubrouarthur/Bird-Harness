from __future__ import annotations

import base64
import binascii
import re

DATA_IMAGE = re.compile("^data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/]{16,}={0,2})$")
MAX_IMAGE_BYTES = 5000000
_MAGIC = {
    "png": lambda b: b[:8] == b"\x89PNG\r\n\x1a\n",
    "jpeg": lambda b: b[:3] == b"\xff\xd8\xff",
    "webp": lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP",
}


def is_data_image(url, max_bytes: int = MAX_IMAGE_BYTES) -> bool:
    if not isinstance(url, str) or len(url) > 40 + max_bytes * 4 // 3 + 4:
        return False
    m = DATA_IMAGE.fullmatch(url)
    if not m:
        return False
    try:
        raw = base64.b64decode(m.group(2), validate=True)
    except (binascii.Error, ValueError):
        return False
    return 0 < len(raw) <= max_bytes and _MAGIC[m.group(1)](raw)


class ToolResult(str):
    """Text observation with validated inline previews, never remote URLs."""

    def __new__(cls, text="", images=()):
        value = super().__new__(cls, text)
        value.images = tuple(filter(is_data_image, images or ()))
        return value
