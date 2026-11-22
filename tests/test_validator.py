import pytest
from modules.upload_validator import ValidationError, validate_image


def test_valid_png(png_bytes):
    info = validate_image(png_bytes, "a.png")
    assert info["format"] == "PNG" and info["width"] == 64


def test_empty_rejected():
    with pytest.raises(ValidationError):
        validate_image(b"", "a.png")


def test_bad_extension(png_bytes):
    with pytest.raises(ValidationError):
        validate_image(png_bytes, "a.gif")


def test_corrupt_rejected():
    with pytest.raises(ValidationError):
        validate_image(b"not an image at all", "a.png")


def test_extension_mismatch_flagged(png_bytes):
    info = validate_image(png_bytes, "fake.jpg")
    assert info["extension_mismatch"] is True
