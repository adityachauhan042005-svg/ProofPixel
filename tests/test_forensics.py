import io

from PIL import Image

from modules.forensics import error_level_analysis


def _jpeg():
    buf = io.BytesIO()
    Image.new("RGB", (80, 60), "blue").save(buf, "JPEG", quality=70)
    return buf.getvalue()


def test_ela_result_format_jpeg():
    r = error_level_analysis(_jpeg())
    for key in ("module", "status", "summary", "details", "limitation", "heatmap", "overlay"):
        assert key in r
    assert r["status"] == "ok"
    assert Image.open(io.BytesIO(r["heatmap"])).size == (80, 60)
    assert Image.open(io.BytesIO(r["overlay"])).size == (80, 60)


def test_ela_png_is_inconclusive(png_bytes):
    r = error_level_analysis(png_bytes)
    assert r["status"] == "inconclusive"
    assert "indicator" in r["limitation"].lower()


def test_ela_flags_pasted_region():
    base = Image.new("RGB", (200, 200), (120, 120, 120))
    for x in range(0, 200, 4):
        for y in range(0, 200, 4):
            base.putpixel((x, y), ((x * 7) % 255, (y * 13) % 255, 90))
    buf = io.BytesIO()
    base.save(buf, "JPEG", quality=60)
    edited = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    patch = Image.effect_noise((40, 40), 80).convert("RGB")
    edited.paste(patch, (80, 80))
    out = io.BytesIO()
    edited.save(out, "JPEG", quality=95)
    r = error_level_analysis(out.getvalue())
    clean = error_level_analysis(buf.getvalue())
    assert r["details"]["flagged_pixels_percent"] > clean["details"]["flagged_pixels_percent"]
