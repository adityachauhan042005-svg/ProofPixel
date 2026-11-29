"""PDF utilities (blueprint B1): extract PDF pages as image files. The original PDF is never changed."""
import io

MAX_PAGES = 50
MAX_BYTES = 25 * 1024 * 1024


def _open(data):
    try:
        import pypdfium2 as pdfium
    except ImportError as e:
        raise RuntimeError("PDF support needs the 'pypdfium2' package (pip install pypdfium2).") from e
    if not data or not data.lstrip()[:5] == b"%PDF-":
        raise ValueError("This file is not a valid PDF.")
    if len(data) > MAX_BYTES:
        raise ValueError("PDF is larger than %d MB." % (MAX_BYTES // (1024 * 1024)))
    try:
        return pdfium.PdfDocument(data)
    except Exception as e:
        raise ValueError("Could not open this PDF (it may be corrupt or password protected).") from e


def pdf_page_count(data):
    doc = _open(data)
    try:
        return len(doc)
    finally:
        doc.close()


def pdf_to_images(data, fmt="PNG", dpi=150):
    """Return a list of (filename, bytes), one per page, in page order."""
    fmt = fmt.upper()
    if fmt not in ("PNG", "JPEG"):
        raise ValueError("Format must be PNG or JPEG.")
    dpi = min(300, max(72, int(dpi)))
    doc = _open(data)
    try:
        n = len(doc)
        if n == 0:
            raise ValueError("This PDF has no pages.")
        if n > MAX_PAGES:
            raise ValueError("PDF has %d pages; the limit is %d." % (n, MAX_PAGES))
        ext = "png" if fmt == "PNG" else "jpg"
        out = []
        for i in range(n):
            page = doc[i]
            img = page.render(scale=dpi / 72.0).to_pil().convert("RGB")
            buf = io.BytesIO()
            if fmt == "JPEG":
                img.save(buf, format="JPEG", quality=90)
            else:
                img.save(buf, format="PNG")
            out.append(("page_%03d.%s" % (i + 1, ext), buf.getvalue()))
            page.close()
        return out
    finally:
        doc.close()
