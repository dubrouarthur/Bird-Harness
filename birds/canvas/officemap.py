from __future__ import annotations

import io
import zipfile

ZIP_MAX_BYTES = 50000000
ZIP_MAX_RATIO = 100


def check_zip(data: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
    except (zipfile.BadZipFile, OSError):
        raise ValueError("not a real Office file (BadZipFile)") from None
    total = sum(i.file_size for i in infos)
    packed = max(1, sum(i.compress_size for i in infos))
    if total > ZIP_MAX_BYTES or (total > 2000000 and total / packed > ZIP_MAX_RATIO):
        raise ValueError("file too large once decompressed")
