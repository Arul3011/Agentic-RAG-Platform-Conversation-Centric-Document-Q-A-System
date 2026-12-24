"""
Content checks for uploads. The file name and Content-Type header are chosen by
the client, so the bytes themselves are inspected before anything parses them.
"""
import re
import zipfile
from typing import BinaryIO

from app.core.config import settings

_DOCX_REQUIRED = {"[Content_Types].xml", "word/document.xml"}
_MAX_ZIP_ENTRIES = 5000


class InvalidFileError(ValueError):
    pass


def safe_display_name(name: str) -> str:
    """Strip directories and control characters from a client-supplied name."""
    name = re.split(r"[/\\]", name)[-1]
    name = "".join(c for c in name if c.isprintable()).strip()
    return name[:255] or "unknown"


def _check_docx(f: BinaryIO) -> None:
    try:
        with zipfile.ZipFile(f) as archive:
            entries = archive.infolist()
    except (zipfile.BadZipFile, ValueError, NotImplementedError) as e:
        raise InvalidFileError("File is not a valid DOCX document") from e
    if not _DOCX_REQUIRED.issubset({e.filename for e in entries}):
        raise InvalidFileError("File is not a valid DOCX document")
    # zipfile never yields more than the declared size, so this bounds memory.
    max_bytes = settings.MAX_DOCX_UNCOMPRESSED_MB * 1024 * 1024
    if len(entries) > _MAX_ZIP_ENTRIES or sum(e.file_size for e in entries) > max_bytes:
        raise InvalidFileError("DOCX document is too large when decompressed")


def _check_text(f: BinaryIO) -> None:
    while chunk := f.read(1024 * 1024):
        if b"\x00" in chunk:
            raise InvalidFileError("File is not a UTF-8 text document")


def validate_content(f: BinaryIO, file_type: str) -> None:
    """Raise InvalidFileError unless the bytes match file_type. Rewinds f."""
    f.seek(0)
    try:
        if file_type == "pdf":
            if b"%PDF-" not in f.read(1024):
                raise InvalidFileError("File is not a valid PDF document")
        elif file_type == "docx":
            _check_docx(f)
        else:
            _check_text(f)
    finally:
        f.seek(0)
