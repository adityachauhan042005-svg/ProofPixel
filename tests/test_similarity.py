import io

import numpy as np
from PIL import Image

from modules.similarity import compare_to_references, dhash, hamming, phash


def _img(seed=1, size=(160, 120)):
    rng = np.random.default_rng(seed)
    small = rng.integers(0, 255, (12, 16, 3), dtype=np.uint8)
    return Image.fromarray(small).resize(size, Image.BICUBIC)


def _bytes(img, fmt="PNG", **kw):
    b = io.BytesIO()
    img.save(b, fmt, **kw)
    return b.getvalue()


def test_identical_image_distance_zero():
    data = _bytes(_img())
    assert hamming(phash(data), phash(data)) == 0
    assert hamming(dhash(data), dhash(data)) == 0


def test_resized_and_recompressed_copy_is_close():
    base = _img()
    a = _bytes(base)
    b = _bytes(base.resize((80, 60)), "JPEG", quality=60)
    assert hamming(phash(a), phash(b)) <= 10


def test_different_image_is_far():
    assert hamming(phash(_bytes(_img(1))), phash(_bytes(_img(2)))) > 16


def test_compare_to_references_ranks_and_handles_bad_file():
    base = _img()
    query = _bytes(base)
    refs = [("other.png", _bytes(_img(5))),
            ("copy.jpg", _bytes(base.resize((80, 60)), "JPEG", quality=60)),
            ("same.png", query),
            ("broken.png", b"not an image")]
    rows = compare_to_references(query, refs)
    assert rows[0]["name"] == "same.png" and rows[0]["identical_file"] is True
    assert rows[1]["name"] == "copy.jpg" and rows[1]["assessment"] in ("Likely near-duplicate", "Possibly related")
    assert rows[-1]["name"] == "broken.png" and rows[-1]["status"] == "unreadable"
