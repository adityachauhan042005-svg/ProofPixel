"""SHA-256 + perceptual hash (Blueprint A1, A6). Owner: Person 1.

Perceptual hash = dHash (difference hash), implemented with Pillow + NumPy
so there is no extra dependency. Similar images -> small Hamming distance.
"""
import hashlib
import io

import numpy as np
from PIL import Image


def sha256_hex(data: bytes) -> str:
    """Identifies exact file bytes. Does NOT prove authorship or truth."""
    return hashlib.sha256(data).hexdigest()


def perceptual_hash(data: bytes, hash_size: int = 8) -> str:
    with Image.open(io.BytesIO(data)) as img:
        gray = img.convert("L").resize((hash_size + 1, hash_size), Image.LANCZOS)
    px = np.asarray(gray, dtype=np.int16)
    bits = (px[:, 1:] > px[:, :-1]).flatten()
    value = 0
    for b in bits:
        value = (value << 1) | int(b)
    return f"{value:0{hash_size * hash_size // 4}x}"


def hash_distance(h1: str, h2: str) -> int:
    """Hamming distance between two perceptual hashes (small = similar)."""
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")
