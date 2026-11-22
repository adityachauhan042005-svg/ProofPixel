"""PDF report generator (Blueprint E1). Owner: Person 2."""
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image as RLImage, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)
from PIL import Image


def _p(text, style):
    return Paragraph(escape(str(text)), style)


def build_pdf(result: dict, image_bytes: bytes) -> bytes:
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    h1, h2 = styles["Title"], styles["Heading2"]
    small = styles["BodyText"].clone("small", fontSize=8, leading=10)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title=f"ProofPixel Report {result['report_id']}")
    story = [_p("ProofPixel Analysis Report", h1)]

    f = result["file"]
    meta_rows = [
        ["Report ID", result["report_id"]],
        ["Analysed at", result["analysed_at"]],
        ["App version", result["app_version"]],
        ["File name", f["original_name"]],
        ["Format / size", f"{f['format']} | {f['width']}x{f['height']} | {f['size_bytes']} bytes"],
        ["SHA-256", f["sha256"]],
        ["Perceptual hash", f["phash"]],
    ]
    t = Table([[_p(a, body), _p(b, small)] for a, b in meta_rows], colWidths=[4 * cm, 13 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [t, Spacer(1, 10)]

    # image preview (scaled down)
    try:
        with Image.open(io.BytesIO(image_bytes)) as im:
            im = im.convert("RGB")
            im.thumbnail((600, 600))
            tmp = io.BytesIO()
            im.save(tmp, format="JPEG")
            tmp.seek(0)
            w, h = im.size
            scale = min(8 * cm / w, 8 * cm / h)
            story += [RLImage(tmp, width=w * scale, height=h * scale), Spacer(1, 10)]
    except Exception:
        story += [_p("(Image preview unavailable)", body)]

    story += [_p("Overall summary", h2), _p(result["overall"], body), Spacer(1, 6)]

    story.append(_p("Findings (each check is separate evidence)", h2))
    for fd in result["findings"]:
        story += [
            _p(f"{fd['module']}  -  status: {fd['status'].upper()}", styles["Heading3"]),
            _p(fd["summary"], body),
        ]
        d = fd.get("details", {})
        if d.get("model"):
            story.append(_p(f"Model: {d['model']}", small))
        if d.get("key_fields"):
            story.append(_p("Key metadata: " + "; ".join(f"{k}={v}" for k, v in d["key_fields"].items()), small))
        if fd.get("limitation"):
            story.append(_p("Limitation: " + fd["limitation"], small))
        story.append(Spacer(1, 6))

    story += [Spacer(1, 8), _p("Important notice", h2),
              _p("ProofPixel supports investigation. It does not label images 'real' or 'fake' "
                 "and must not be used alone to accuse a person or make legal decisions. "
                 "SHA-256 identifies exact file bytes only; it does not prove authorship or truth.", small)]
    doc.build(story)
    return buf.getvalue()
