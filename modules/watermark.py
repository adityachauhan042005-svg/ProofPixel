"""Watermark and creator information (blueprint C3). Creates a NEW copy; the original is never changed."""
import io

from PIL import Image, ImageDraw, ImageFont

POSITIONS = ["Top-left", "Top-right", "Center", "Bottom-left", "Bottom-right"]


def _font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def _xy(position, base_w, base_h, w, h):
    m = max(4, int(min(base_w, base_h) * 0.02))
    x = {"Top-left": m, "Bottom-left": m, "Top-right": base_w - w - m,
         "Bottom-right": base_w - w - m, "Center": (base_w - w) // 2}[position]
    y = {"Top-left": m, "Top-right": m, "Bottom-left": base_h - h - m,
         "Bottom-right": base_h - h - m, "Center": (base_h - h) // 2}[position]
    return max(0, x), max(0, y)


def add_watermark(data, text="", position="Bottom-right", opacity=0.5, size_pct=6,
                  logo_bytes=None, creator="", copyright_text=""):
    """Return PNG bytes of a watermarked copy. Text and/or logo; optional creator/copyright in EXIF."""
    if position not in POSITIONS:
        raise ValueError("Unknown position: " + str(position))
    opacity = min(1.0, max(0.05, float(opacity)))
    base = Image.open(io.BytesIO(data)).convert("RGBA")
    bw, bh = base.size
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))

    if text and text.strip():
        size = max(10, int(bw * size_pct / 100))
        font = _font(size)
        draw = ImageDraw.Draw(layer)
        box = draw.textbbox((0, 0), text, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
        x, y = _xy(position, bw, bh, tw, th)
        a = int(255 * opacity)
        draw.text((x + 1 - box[0], y + 1 - box[1]), text, font=font, fill=(0, 0, 0, a // 2))
        draw.text((x - box[0], y - box[1]), text, font=font, fill=(255, 255, 255, a))

    if logo_bytes:
        logo = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
        lw = max(8, int(bw * size_pct / 100 * 2))
        lh = max(8, int(logo.height * lw / logo.width))
        logo = logo.resize((lw, lh))
        alpha = logo.getchannel("A").point(lambda v: int(v * opacity))
        logo.putalpha(alpha)
        x, y = _xy(position, bw, bh, lw, lh)
        layer.alpha_composite(logo, (x, y))

    out = Image.alpha_composite(base, layer).convert("RGB")
    exif = Image.Exif()
    if creator:
        exif[0x013B] = creator
    if copyright_text:
        exif[0x8298] = copyright_text
    buf = io.BytesIO()
    if creator or copyright_text:
        out.save(buf, format="PNG", exif=exif)
    else:
        out.save(buf, format="PNG")
    return buf.getvalue()
