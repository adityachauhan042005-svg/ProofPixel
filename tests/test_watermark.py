import io

from PIL import Image

from modules.watermark import POSITIONS, add_watermark


def test_watermark_changes_image_keeps_size(png_bytes):
    out = add_watermark(png_bytes, "ProofPixel")
    a = Image.open(io.BytesIO(png_bytes))
    b = Image.open(io.BytesIO(out))
    assert a.size == b.size
    assert a.convert("RGB").tobytes() != b.convert("RGB").tobytes()


def test_watermark_all_positions(png_bytes):
    for pos in POSITIONS:
        assert add_watermark(png_bytes, "WM", position=pos)


def test_watermark_creator_info(png_bytes):
    out = add_watermark(png_bytes, "x", creator="Aditya", copyright_text="(c) 2026")
    exif = Image.open(io.BytesIO(out)).getexif()
    assert exif.get(0x013B) == "Aditya"
    assert exif.get(0x8298) == "(c) 2026"


def test_logo_watermark(png_bytes):
    logo = io.BytesIO()
    Image.new("RGBA", (20, 20), (0, 0, 255, 255)).save(logo, "PNG")
    out = add_watermark(png_bytes, "", logo_bytes=logo.getvalue())
    assert out != png_bytes
