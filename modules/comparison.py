"""Image comparison workspace (Blueprint B2). Owner: Person 2."""
import io

import numpy as np
from PIL import Image, ImageChops

from modules.hashing import hash_distance, perceptual_hash, sha256_hex


def _open_rgb(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data)).convert("RGB")


def _png(img: Image.Image) -> bytes:
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def overlay(a: bytes, b: bytes, opacity: float = 0.5) -> bytes:
    ia, ib = _open_rgb(a), _open_rgb(b)
    ib = ib.resize(ia.size)
    return _png(Image.blend(ia, ib, opacity))


def difference(a: bytes, b: bytes) -> bytes:
    ia, ib = _open_rgb(a), _open_rgb(b)
    ib = ib.resize(ia.size)
    diff = ImageChops.difference(ia, ib)
    # boost so small changes are visible
    arr = np.clip(np.asarray(diff).astype(np.int16) * 4, 0, 255).astype(np.uint8)
    return _png(Image.fromarray(arr))


def compare_summary(a: bytes, b: bytes) -> dict:
    ia, ib = _open_rgb(a), _open_rgb(b)
    ib_r = ib.resize(ia.size)
    arr = np.asarray(ImageChops.difference(ia, ib_r)).astype(np.float32)
    dist = hash_distance(perceptual_hash(a), perceptual_hash(b))
    return {
        "identical_bytes": sha256_hex(a) == sha256_hex(b),
        "size_a": f"{ia.width}x{ia.height}",
        "size_b": f"{ib.width}x{ib.height}",
        "bytes_a": len(a),
        "bytes_b": len(b),
        "phash_distance": int(dist),
        "mean_pixel_difference": round(float(arr.mean()), 2),
        "note": "phash distance 0-5 usually means near-duplicate; this is an indicator, not proof.",
    }
