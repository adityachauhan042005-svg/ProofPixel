"""Manipulation indicators (blueprint A5): Error Level Analysis (ELA) with a heatmap.
ELA re-saves the image as JPEG and shows where the re-save error differs. It is only an INDICATOR."""
import io

import numpy as np
from PIL import Image, ImageChops

try:
    import cv2
except Exception:  # OpenCV missing: fall back to a grey heatmap
    cv2 = None

LIMITATION = ("ELA is an indicator, not proof of editing. Compression, resizing, screenshots and "
              "re-saving also change error levels, and results are most meaningful for JPEG files.")


def _png(arr):
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


def error_level_analysis(data, quality=90):
    """Return a result dict (same keys as other modules) plus 'heatmap' and 'overlay' PNG bytes."""
    src = Image.open(io.BytesIO(data))
    fmt = (src.format or "").upper()
    img = src.convert("RGB")

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    resaved = Image.open(buf).convert("RGB")

    diff = np.asarray(ImageChops.difference(img, resaved)).astype(np.float32).max(axis=2)
    ref = max(float(np.percentile(diff, 99.5)), 1.0)
    norm = np.clip(diff / ref * 255.0, 0, 255).astype(np.uint8)

    if cv2 is not None and hasattr(cv2, "applyColorMap") and hasattr(cv2, "cvtColor"):
        heat = cv2.cvtColor(cv2.applyColorMap(norm, cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
    else:
        heat = np.stack([norm, norm, norm], axis=2)
    base = np.asarray(img)
    overlay = (0.5 * base + 0.5 * heat).astype(np.uint8)

    mean, std = float(diff.mean()), float(diff.std())
    flagged = float((diff > mean + 3 * std).mean()) if std > 0 else 0.0
    details = {
        "method": "Error Level Analysis (JPEG re-save at quality %d)" % quality,
        "source_format": fmt or "unknown",
        "mean_error": round(mean, 3),
        "max_error": round(float(diff.max()), 3),
        "flagged_pixels_percent": round(flagged * 100, 2),
    }

    pct = flagged * 100
    if fmt != "JPEG":
        status = "inconclusive"
        summary = ("ELA is most meaningful for JPEG files; this image is %s, so treat the heatmap with extra caution. "
                   "%.1f%% of pixels have error levels well above the image average." % (fmt or "of unknown format", pct))
    else:
        status = "ok"
        summary = ("Heatmap generated. %.1f%% of pixels have error levels well above the image average. "
                   "Look for regions that stand out; this is an indicator only and the threshold is not calibrated." % pct)

    return {"module": "Manipulation indicators (ELA)", "status": status, "summary": summary,
            "details": details, "limitation": LIMITATION,
            "heatmap": _png(heat), "overlay": _png(overlay)}
