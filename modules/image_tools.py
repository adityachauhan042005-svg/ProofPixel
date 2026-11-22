"""Image/PDF utilities (Blueprint B1). Owner: Person 2.
Every function returns NEW bytes; the original is never modified."""
import io

from PIL import Image


def _open(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data))


def convert_format(data: bytes, target: str = "PNG") -> bytes:
    target = target.upper()
    img = _open(data)
    if target == "JPEG" and img.mode in ("RGBA", "P", "LA"):
        img = img.convert("RGB")
    out = io.BytesIO()
    img.save(out, format=target)
    return out.getvalue()


def resize_image(data: bytes, width: int, height: int) -> bytes:
    img = _open(data)
    fmt = img.format or "PNG"
    out = io.BytesIO()
    img.resize((width, height), Image.LANCZOS).save(out, format=fmt)
    return out.getvalue()


def crop_image(data: bytes, left: int, top: int, right: int, bottom: int) -> bytes:
    img = _open(data)
    fmt = img.format or "PNG"
    out = io.BytesIO()
    img.crop((left, top, right, bottom)).save(out, format=fmt)
    return out.getvalue()


def rotate_image(data: bytes, degrees: int) -> bytes:
    img = _open(data)
    fmt = img.format or "PNG"
    out = io.BytesIO()
    img.rotate(-degrees, expand=True).save(out, format=fmt)
    return out.getvalue()


def compress_image(data: bytes, quality: int = 70) -> bytes:
    """Re-save as JPEG with given quality (1-95)."""
    img = _open(data).convert("RGB")
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=quality, optimize=True)
    return out.getvalue()


def images_to_pdf(images: list[bytes]) -> bytes:
    """Combine several images into one PDF (keeps the given order)."""
    pages = [_open(b).convert("RGB") for b in images]
    out = io.BytesIO()
    pages[0].save(out, format="PDF", save_all=True, append_images=pages[1:])
    return out.getvalue()
