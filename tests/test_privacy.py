import io

import pytest
from PIL import Image

from modules.privacy import (detect_faces, redact_regions, remove_selected_metadata,
                             scan_metadata_privacy, GROUPS)


def _jpeg_with_exif():
    img = Image.new("RGB", (64, 64), (200, 100, 50))
    exif = Image.Exif()
    exif[0x010F] = "TestMake"
    exif[0x0131] = "TestEditor"
    exif[0x013B] = "Test Owner"
    exif.get_ifd(0x8769)[0x9003] = "2026:01:01 10:00:00"
    exif.get_ifd(0x8825)[1] = "N"
    out = io.BytesIO()
    img.save(out, "JPEG", exif=exif.tobytes())
    return out.getvalue()


def _png(color=(255, 255, 255)):
    out = io.BytesIO()
    Image.new("RGB", (100, 100), color).save(out, "PNG")
    return out.getvalue()


def _striped():
    img = Image.new("RGB", (100, 100), "white")
    for x in range(0, 100, 4):
        img.paste((0, 0, 0), (x, 0, x + 2, 100))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def _open(data):
    return Image.open(io.BytesIO(data)).convert("RGB")


def _keys(data):
    return {item["key"] for item in scan_metadata_privacy(data)}


def test_scan_finds_groups_and_hides_coordinates():
    items = {i["key"]: i for i in scan_metadata_privacy(_jpeg_with_exif())}
    assert {"gps", "owner", "datetime", "device", "software"} <= set(items)
    assert items["gps"]["value"] == "present (coordinates hidden here)"


def test_clean_image_has_no_findings():
    assert scan_metadata_privacy(_png()) == []


def test_selective_removal_keeps_other_fields():
    original = _jpeg_with_exif()
    before = bytes(original)
    cleaned = remove_selected_metadata(original, ["gps", "owner"])
    assert _keys(cleaned) == {"datetime", "device", "software"}
    assert original == before


def test_remove_all_groups():
    assert _keys(remove_selected_metadata(_jpeg_with_exif(), list(GROUPS))) == set()


def test_unknown_group_rejected():
    with pytest.raises(ValueError):
        remove_selected_metadata(_png(), ["nope"])


@pytest.mark.parametrize("mode", ["mask", "blur"])
def test_redaction_changes_only_the_box(mode):
    data = _striped()
    result = _open(redact_regions(data, [(20, 20, 40, 40)], mode))
    source = _open(data)
    box = (20, 20, 60, 60)
    assert result.crop(box).tobytes() != source.crop(box).tobytes()
    assert result.crop((0, 0, 100, 20)).tobytes() == source.crop((0, 0, 100, 20)).tobytes()
    assert result.crop((60, 0, 100, 100)).tobytes() == source.crop((60, 0, 100, 100)).tobytes()


def test_boxes_outside_image_are_ignored():
    data = _striped()
    result = _open(redact_regions(data, [(500, 500, 10, 10)], "mask"))
    assert result.tobytes() == _open(data).tobytes()


def test_face_detection_returns_list_on_blank_image():
    try:
        faces = detect_faces(_png())
    except RuntimeError as error:
        pytest.skip(str(error))
    assert faces == []
