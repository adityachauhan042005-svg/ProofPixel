from modules.hashing import hash_distance, perceptual_hash, sha256_hex


def test_sha256_known_value():
    assert sha256_hex(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_same_image_zero_distance(png_bytes):
    h = perceptual_hash(png_bytes)
    assert hash_distance(h, h) == 0
