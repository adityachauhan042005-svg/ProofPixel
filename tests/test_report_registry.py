import io

from PIL import Image

from modules import report_registry as registry

RESULT = {
    "report_id": "PP-TEST-1",
    "analysed_at": "2026-11-29 15:00",
    "app_version": "test",
    "file": {"original_name": "a.png", "format": "PNG", "width": 8, "height": 8,
             "size_bytes": 100, "sha256": "ab" * 32, "phash": "0" * 16},
    "overall": "Test summary",
    "findings": [],
}


def test_save_and_find_by_id_or_qr_text(tmp_path):
    db = tmp_path / "r.db"
    registry.save_report(RESULT, db_path=db)
    assert registry.find_report(" PP-TEST-1 ", db_path=db)["file_name"] == "a.png"
    qr_text = "ProofPixel report\nID: PP-TEST-1\nSHA-256: " + "ab" * 32
    assert registry.find_report(qr_text, db_path=db)["sha256"] == "ab" * 32


def test_unknown_id(tmp_path):
    assert registry.find_report("nope", db_path=tmp_path / "r.db") is None


def test_build_and_register(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "DB_PATH", tmp_path / "r.db")
    image = io.BytesIO()
    Image.new("RGB", (8, 8)).save(image, "PNG")
    assert registry.build_and_register(RESULT, image.getvalue()).startswith(b"%PDF")
    assert registry.find_report("PP-TEST-1") is not None
