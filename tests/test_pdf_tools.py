import io

import pytest
from PIL import Image

pytest.importorskip("pypdfium2")

from modules.pdf_tools import MAX_PAGES, pdf_page_count, pdf_to_images


def _pdf(pages=2):
    imgs = [Image.new("RGB", (120 + 10 * i, 80), (200, 30 * i, 60)) for i in range(pages)]
    buf = io.BytesIO()
    imgs[0].save(buf, format="PDF", save_all=True, append_images=imgs[1:])
    return buf.getvalue()


def test_page_count_and_order():
    data = _pdf(3)
    assert pdf_page_count(data) == 3
    pages = pdf_to_images(data, "PNG", 72)
    assert [n for n, _ in pages] == ["page_001.png", "page_002.png", "page_003.png"]
    widths = [Image.open(io.BytesIO(b)).width for _, b in pages]
    assert widths == sorted(widths)


def test_jpeg_output():
    pages = pdf_to_images(_pdf(1), "JPEG", 100)
    assert pages[0][0].endswith(".jpg")
    assert Image.open(io.BytesIO(pages[0][1])).format == "JPEG"


def test_dpi_changes_size():
    data = _pdf(1)
    small = Image.open(io.BytesIO(pdf_to_images(data, "PNG", 72)[0][1]))
    big = Image.open(io.BytesIO(pdf_to_images(data, "PNG", 144)[0][1]))
    assert big.width > small.width


def test_invalid_pdf_rejected():
    with pytest.raises(ValueError):
        pdf_to_images(b"not a pdf")
    with pytest.raises(ValueError):
        pdf_to_images(b"%PDF-1.4 broken broken")


def test_bad_format_rejected():
    with pytest.raises(ValueError):
        pdf_to_images(_pdf(1), "GIF")
