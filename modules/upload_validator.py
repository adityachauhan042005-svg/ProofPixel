"""File intake + validation (Blueprint A1). Owner: Person 1."""
import io
import uuid
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from config.settings import (ALLOWED_EXTENSIONS, ALLOWED_FORMATS,
                             MAX_FILE_SIZE_MB, UPLOAD_DIR)


class ValidationError(Exception):
    """Raised when an uploaded file is rejected."""


def validate_image(data: bytes, filename: str) -> dict:
    """Validate bytes of an uploaded file. Returns basic file info or raises ValidationError."""
    if not data:
        raise ValidationError("Empty file.")

    size_mb = len(data) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise ValidationError(f"File too large ({size_mb:.1f} MB). Max {MAX_FILE_SIZE_MB} MB.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"Unsupported extension '{ext}'. Allowed: JPG, PNG, WEBP.")

    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()  # detects corrupt files
        with Image.open(io.BytesIO(data)) as img:
            fmt, width, height, mode = img.format, img.width, img.height, img.mode
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValidationError("File is corrupt or not a real image.")

    if fmt not in ALLOWED_FORMATS:
        raise ValidationError(f"Actual content type '{fmt}' not supported.")

    ext_ok = {"JPEG": {".jpg", ".jpeg"}, "PNG": {".png"}, "WEBP": {".webp"}}[fmt]
    extension_mismatch = ext not in ext_ok

    return {
        "original_name": Path(filename).name,
        "format": fmt,
        "width": width,
        "height": height,
        "mode": mode,
        "size_bytes": len(data),
        "extension_mismatch": extension_mismatch,
    }


def save_upload(data: bytes, filename: str) -> Path:
    """Save original under a random name (never trust user filenames)."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    ext = Path(filename).suffix.lower()
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(data)
    return path
