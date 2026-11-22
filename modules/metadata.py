"""EXIF / metadata examination (Blueprint A3). Owner: Person 1."""
import io

from PIL import ExifTags, Image

from modules.result import make_result

LIMIT = ("Missing metadata is NOT proof of manipulation: many platforms and "
         "editing tools strip metadata.")

KEY_FIELDS = ["Make", "Model", "DateTime", "DateTimeOriginal", "Software", "Artist", "Copyright"]


def _gps_to_text(gps: dict) -> str | None:
    try:
        def conv(v):
            d, m, s = [float(x) for x in v]
            return d + m / 60 + s / 3600
        lat = conv(gps[2]) * (-1 if gps.get(1) == "S" else 1)
        lon = conv(gps[4]) * (-1 if gps.get(3) == "W" else 1)
        return f"{lat:.6f}, {lon:.6f}"
    except Exception:
        return None


def extract_metadata(data: bytes) -> dict:
    with Image.open(io.BytesIO(data)) as img:
        exif = img.getexif()
        tags = {}
        for tag_id, value in exif.items():
            name = ExifTags.TAGS.get(tag_id, str(tag_id))
            if isinstance(value, bytes):
                value = f"<{len(value)} bytes>"
            tags[name] = str(value)
        gps_text = None
        try:
            gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo)
            if gps_ifd:
                gps_text = _gps_to_text(dict(gps_ifd))
        except Exception:
            pass
        return {"tags": tags, "gps": gps_text, "dimensions": f"{img.width}x{img.height}"}


def analyse_metadata(data: bytes):
    meta = extract_metadata(data)
    tags = meta["tags"]
    if not tags:
        return make_result("Metadata", "inconclusive",
                           "No EXIF metadata found.", meta, LIMIT)
    key = {k: tags[k] for k in KEY_FIELDS if k in tags}
    notes = []
    if "Software" in tags:
        notes.append(f"Software tag present: {tags['Software']}")
    if meta["gps"]:
        notes.append("GPS location present (privacy-sensitive).")
    meta["key_fields"] = key
    meta["notes"] = notes
    summary = f"{len(tags)} metadata fields found." + (" " + " ".join(notes) if notes else "")
    return make_result("Metadata", "ok", summary, meta, LIMIT)


def strip_metadata(data: bytes) -> bytes:
    """Return a NEW copy of the image without EXIF (original is untouched)."""
    with Image.open(io.BytesIO(data)) as img:
        fmt = img.format or "PNG"
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))
        out = io.BytesIO()
        clean.save(out, format=fmt)
        return out.getvalue()
