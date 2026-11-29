import io

import pytest
from PIL import Image

from modules.captioning import suggest_caption


def _png():
    out = io.BytesIO()
    Image.new("RGB", (16, 16)).save(out, "PNG")
    return out.getvalue()


def test_caption_is_tidied():
    assert suggest_caption(_png(), generate=lambda image: " a black square ") == "A black square."


def test_model_failure_is_reported():
    def broken(image):
        raise OSError("no internet")

    with pytest.raises(RuntimeError):
        suggest_caption(_png(), generate=broken)


def test_empty_caption_rejected():
    with pytest.raises(RuntimeError):
        suggest_caption(_png(), generate=lambda image: "  ")
