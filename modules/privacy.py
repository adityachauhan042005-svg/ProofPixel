"""Privacy scan: list sensitive metadata, remove it from a copy, blur or mask regions."""
import io

from PIL import Image, ImageDraw, ImageFilter, ImageOps

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    cv2 = None
    np = None

EXIF_IFD = 0x8769
GPS_IFD = 0x8825
INTEROP_TAG = 0xA005

# key: (label, risk, base-IFD tags, Exif-IFD tags)
GROUPS = {
    "gps": ("GPS location", "high", [], []),
    "serial": ("Camera / lens serial number", "high", [], [0xA431, 0xA435, 0xA432]),
    "owner": ("Owner or author name", "high", [0x013B, 0x9C9D], [0xA430]),
    "datetime": ("Date and time", "medium", [0x0132], [0x9003, 0x9004]),
    "device": ("Camera make and model", "medium", [0x010F, 0x0110], [0xA434]),
    "comments": ("Description and comments", "medium", [0x010E, 0x9C9B, 0x9C9C], [0x9286]),
    "makernote": ("Maker notes (manufacturer data)", "medium", [], [0x927C]),
    "software": ("Editing software", "low", [0x0131], []),
    "copyright": ("Copyright text", "low", [0x8298], []),
}

LIMITATION = (
    "Only the listed EXIF fields are read. XMP is dropped when a copy is exported. "
    "Sensitive content visible in the picture itself must be checked by a person."
)

NO_FACE_DETECTOR = "This OpenCV installation has no face detector (reinstall opencv-python)."


def _show(value):
    if isinstance(value, bytes):
        text = value.replace(b"\x00", b"").decode("utf-8", "replace")
        if not text.isprintable():
            return "present (binary data)"
    else:
        text = str(value)
    text = text.strip("\x00 ").strip()
    if not text:
        return "present"
    return text if len(text) <= 80 else text[:77] + "..."


def scan_metadata_privacy(data):
    """Return a list of {key,label,risk,value} for sensitive EXIF groups found."""
    with Image.open(io.BytesIO(data)) as img:
        img.load()
        exif = img.getexif()
        base = dict(exif)
        sub = dict(exif.get_ifd(EXIF_IFD))
        gps = dict(exif.get_ifd(GPS_IFD))
    found = []
    for key, (label, risk, base_tags, sub_tags) in GROUPS.items():
        if key == "gps":
            if gps:
                found.append({"key": key, "label": label, "risk": risk,
                              "value": "present (coordinates hidden here)"})
            continue
        values = [base[t] for t in base_tags if t in base]
        values += [sub[t] for t in sub_tags if t in sub]
        if values:
            found.append({"key": key, "label": label, "risk": risk, "value": _show(values[0])})
    return found


def _normalised(data):
    """Open the image and apply its EXIF orientation. Returns (image, format)."""
    img = Image.open(io.BytesIO(data))
    fmt = img.format
    img.load()
    return ImageOps.exif_transpose(img), fmt


def remove_selected_metadata(data, keys):
    """Return bytes of a COPY without the selected groups. The input is not changed."""
    keys = list(keys)
    unknown = [k for k in keys if k not in GROUPS]
    if unknown:
        raise ValueError("Unknown metadata group: " + ", ".join(unknown))
    img, fmt = _normalised(data)
    if fmt not in ("JPEG", "PNG", "WEBP"):
        raise ValueError("Only JPEG, PNG and WEBP images are supported.")

    exif = img.getexif()
    sub = exif.get_ifd(EXIF_IFD) if EXIF_IFD in exif else {}
    sub.pop(INTEROP_TAG, None)
    if GPS_IFD in exif:
        exif.get_ifd(GPS_IFD)  # load it so that it is kept when not selected
    for key in keys:
        _, _, base_tags, sub_tags = GROUPS[key]
        for tag in base_tags:
            if tag in exif:
                del exif[tag]
        for tag in sub_tags:
            sub.pop(tag, None)
    if "gps" in keys and GPS_IFD in exif:
        del exif[GPS_IFD]
    if EXIF_IFD in exif and not sub:
        del exif[EXIF_IFD]
    exif_bytes = exif.tobytes() if len(exif) else b""

    if fmt == "JPEG" and img.mode not in ("RGB", "L", "CMYK"):
        img = img.convert("RGB")
    icc = img.info.get("icc_profile")
    img.info = {}  # drop XMP, comments and text chunks
    options = {}
    if exif_bytes:
        options["exif"] = exif_bytes
    if icc:
        options["icc_profile"] = icc
    if fmt in ("JPEG", "WEBP"):
        options["quality"] = 95
    img._exif = None
    out = io.BytesIO()
    img.save(out, format=fmt, **options)
    return out.getvalue()


def detect_faces(data):
    """Return [(x, y, w, h)] found by the OpenCV Haar cascade."""
    if cv2 is None or not hasattr(cv2, "CascadeClassifier") or not hasattr(cv2, "data"):
        raise RuntimeError(NO_FACE_DETECTOR)
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    if cascade.empty():
        raise RuntimeError(NO_FACE_DETECTOR)
    img, _ = _normalised(data)
    grey = np.array(img.convert("L"))
    faces = cascade.detectMultiScale(grey, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    return [tuple(int(v) for v in face) for face in faces]


def redact_regions(data, boxes, mode="blur"):
    """Blur or mask the boxes and return PNG bytes without metadata."""
    if mode not in ("blur", "mask"):
        raise ValueError("mode must be 'blur' or 'mask'")
    source, _ = _normalised(data)
    img = source.convert("RGBA" if "A" in source.getbands() or "transparency" in source.info else "RGB")
    for x, y, w, h in boxes:
        left, top = max(0, int(x)), max(0, int(y))
        right, bottom = min(img.width, int(x + w)), min(img.height, int(y + h))
        if right <= left or bottom <= top:
            continue
        area = (left, top, right, bottom)
        if mode == "mask":
            ImageDraw.Draw(img).rectangle((left, top, right - 1, bottom - 1), fill="black")
        else:
            radius = max(6, min(right - left, bottom - top) / 4)
            img.paste(img.crop(area).filter(ImageFilter.GaussianBlur(radius)), area)
    img.info = {}
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()
