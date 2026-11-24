from modules import comparison, image_tools
from modules.metadata import analyse_metadata, strip_metadata
from modules.report_generator import build_pdf
from services.analysis_service import run_all


def test_metadata_none_is_inconclusive(png_bytes):
    r = analyse_metadata(png_bytes)
    assert r["status"] == "inconclusive"


def test_strip_metadata_keeps_image(jpg_bytes):
    out = strip_metadata(jpg_bytes)
    assert out[:2] == b"\xff\xd8"  # still a JPEG


def test_image_tools(png_bytes):
    assert image_tools.convert_format(png_bytes, "JPEG")[:2] == b"\xff\xd8"
    assert image_tools.images_to_pdf([png_bytes, png_bytes])[:4] == b"%PDF"
    assert image_tools.compress_image(png_bytes, 50)[:2] == b"\xff\xd8"


def test_compare_identical(png_bytes):
    s = comparison.compare_summary(png_bytes, png_bytes)
    assert s["identical_bytes"] and s["phash_distance"] == 0


def test_full_pipeline_and_pdf(png_bytes):
    res = run_all(png_bytes, "x.png", run_ai=False)
    assert len(res["findings"]) == 3
    assert "real" not in res["overall"].lower().split()  # never a plain verdict
    assert build_pdf(res, png_bytes)[:4] == b"%PDF"

def test_crop(png_bytes):
    import io
    from PIL import Image
    out = image_tools.crop_image(png_bytes, 0, 0, 10, 10)
    assert Image.open(io.BytesIO(out)).size == (10, 10)


def test_corrupt_file_rejected():
    import pytest
    from modules.upload_validator import validate_image, ValidationError
    with pytest.raises(ValidationError):
        validate_image(b"this is not an image", "fake.png")


def test_oversized_file_rejected():
    import pytest
    from modules.upload_validator import validate_image, ValidationError
    with pytest.raises(ValidationError):
        validate_image(bytes(300 * 1024 * 1024), "big.png")


def test_exif_image_is_read():
    import io
    from PIL import Image
    img = Image.new("RGB", (20, 20), "red")
    exif = Image.Exif()
    exif[0x010F] = "TestCamera"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    result = analyse_metadata(buf.getvalue())
    assert result
