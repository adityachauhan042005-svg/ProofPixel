"""PDF report generator (Blueprint E1). Owner: Person 2."""
import io
from xml.sax.saxutils import escape

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image as RLImage, KeepTogether, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)
from PIL import Image

BRAND = colors.HexColor("#1F3A5F")
LIGHT = colors.HexColor("#F2F5F9")
STATUS_COLORS = {
    "ok": colors.HexColor("#2E7D32"),
    "inconclusive": colors.HexColor("#E08E0B"),
    "unavailable": colors.HexColor("#757575"),
    "error": colors.HexColor("#C62828"),
}


def _p(text, style):
    return Paragraph(escape(str(text)), style)

def _styles():
    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=10, leading=14)
    return {
        "body": body,
        "small": ParagraphStyle("small", parent=body, fontSize=8.5, leading=11),
        "title": ParagraphStyle("title", parent=base["Title"], textColor=BRAND, fontSize=22, spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle", parent=body, alignment=TA_CENTER,
                                   textColor=colors.grey, spaceAfter=12),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], textColor=BRAND,
                             spaceBefore=12, spaceAfter=6),
        "head_white": ParagraphStyle("head_white", parent=body, textColor=colors.white, fontSize=11),
        "status": ParagraphStyle("status", parent=body, textColor=colors.white,
                                 alignment=TA_CENTER, fontSize=10),
    }


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.1 * cm, doc.title)
    canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _finding_block(fd, st):
    status = str(fd.get("status", "")).lower()
    color = STATUS_COLORS.get(status, colors.grey)

    head = Table(
        [[Paragraph(f"<b>{escape(str(fd['module']))}</b>", st["head_white"]),
          Paragraph(f"<b>{escape(status.upper())}</b>", st["status"])]],
        colWidths=[12.5 * cm, 4.5 * cm])
    head.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), BRAND),
        ("BACKGROUND", (1, 0), (1, 0), color),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    block = [head, Spacer(1, 4), _p(fd.get("summary", ""), st["body"])]

    d = fd.get("details", {}) or {}
    if d.get("model"):
        block.append(_p(f"Model: {d['model']}", st["small"]))
    if d.get("key_fields"):
        block.append(_p("Key metadata: " + "; ".join(f"{k}={v}" for k, v in d["key_fields"].items()),
                        st["small"]))

    if fd.get("limitation"):
        lim = Table([[_p("Limitation: " + fd["limitation"], st["small"])]], colWidths=[17 * cm])
        lim.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF4E5")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E08E0B")),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        block += [Spacer(1, 4), lim]

    block.append(Spacer(1, 12))
    return KeepTogether(block)


def build_pdf(result: dict, image_bytes: bytes) -> bytes:
    st = _styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title=f"ProofPixel Report {result['report_id']}")
    story = [_p("ProofPixel Analysis Report", st["title"]),
             _p("AI Content Authenticity and Provenance Verification", st["subtitle"])]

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
    t = Table([[_p(a, st["body"]), _p(b, st["small"])] for a, b in meta_rows],
              colWidths=[4 * cm, 13 * cm])
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story += [t, Spacer(1, 12)]

    # image preview (scaled down, centered)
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
        story += [_p("(Image preview unavailable)", st["body"])]

    story += [_p("Overall summary", st["h2"]), _p(result["overall"], st["body"])]

    story.append(_p("Findings (each check is separate evidence)", st["h2"]))
    for fd in result["findings"]:
        story.append(_finding_block(fd, st))

    qr_text = f"ProofPixel report\nID: {result['report_id']}\nSHA-256: {f['sha256']}"
    widget = QrCodeWidget(qr_text)
    x1, y1, x2, y2 = widget.getBounds()
    size = 3.5 * cm
    drawing = Drawing(size, size, transform=[size / (x2 - x1), 0, 0, size / (y2 - y1), 0, 0])
    drawing.add(widget)
    story.append(KeepTogether([
        _p("Report lookup", st["h2"]), drawing,
        _p("Scan this code and paste the text into ProofPixel (Library page) on the computer "
           "that made this report.", st["small"])]))

    notice = Table([[_p(
        "ProofPixel supports investigation. It does not label images 'real' or 'fake' "
        "and must not be used alone to accuse a person or make legal decisions. "
        "SHA-256 identifies exact file bytes only; it does not prove authorship or truth.",
        st["small"])]], colWidths=[17 * cm])
    notice.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, BRAND),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [Spacer(1, 8), KeepTogether([_p("Important notice", st["h2"]), notice])]

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()