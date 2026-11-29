"""Similarity and reuse investigation (blueprint A6): perceptual hashes and near-duplicate matching.
Compares an image with a USER-PROVIDED reference collection. A match means the images look alike;
it does NOT prove which one is the original source."""
import hashlib
import io

import numpy as np
from PIL import Image

LIMITATION = ("Similarity is measured on a small perceptual hash. A close match means the images look alike; "
              "it does not prove which image is the original or who made it. Thresholds are not calibrated.")


def _dct_matrix(n):
    k = np.arange(n)[:, None]
    i = np.arange(n)[None, :]
    m = np.cos(np.pi * (2 * i + 1) * k / (2 * n)) * np.sqrt(2.0 / n)
    m[0, :] = np.sqrt(1.0 / n)
    return m


_DCT = _dct_matrix(32)


def _open_gray(data):
    return Image.open(io.BytesIO(data)).convert("L")


def phash(data):
    """64-bit DCT perceptual hash as an int."""
    img = _open_gray(data).resize((32, 32), Image.LANCZOS)
    a = np.asarray(img, dtype=np.float64)
    low = (_DCT @ a @ _DCT.T)[:8, :8].flatten()
    med = np.median(low[1:])
    bits = (low > med).astype(int)
    return int("".join(map(str, bits)), 2)


def dhash(data):
    """64-bit difference hash as an int."""
    img = _open_gray(data).resize((9, 8), Image.LANCZOS)
    a = np.asarray(img, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten().astype(int)
    return int("".join(map(str, bits)), 2)


def hamming(a, b):
    return bin(a ^ b).count("1")


def hash_hex(value):
    return format(value, "016x")


def compare_to_references(query_bytes, references):
    """references: list of (name, bytes). Returns a list of dicts, best match first."""
    qp, qd = phash(query_bytes), dhash(query_bytes)
    qsha = hashlib.sha256(query_bytes).hexdigest()
    rows = []
    for name, data in references:
        try:
            p, d = hamming(qp, phash(data)), hamming(qd, dhash(data))
        except Exception:
            rows.append({"name": name, "status": "unreadable", "phash_distance": None, "dhash_distance": None,
                         "similarity_percent": None, "identical_file": False, "assessment": "Could not read this file"})
            continue
        if p <= 8 and d <= 12:
            label = "Likely near-duplicate"
        elif p <= 16:
            label = "Possibly related"
        else:
            label = "Different"
        rows.append({"name": name, "status": "ok", "phash_distance": p, "dhash_distance": d,
                     "similarity_percent": round((1 - p / 64) * 100, 1),
                     "identical_file": hashlib.sha256(data).hexdigest() == qsha, "assessment": label})
    def _key(r):
        if r["phash_distance"] is None:
            return (1, 0, 0, 0)
        return (0, r["phash_distance"], r["dhash_distance"], 0 if r["identical_file"] else 1)

    rows.sort(key=_key)
    return rows
