"""Image Tools page: pick a tool with a button, then process one or many images."""
import io

import streamlit as st
from PIL import Image

from modules import image_tools
from modules.pdf_tools import pdf_page_count, pdf_to_images
from ui.components import TYPES, empty, extension_of, go, is_valid, make_zip, page_header, show

# (tool name, button label)
_TOOLS = [("Convert", "\U0001F504 Convert"), ("Resize", "\U0001F4D0 Resize"), ("Crop", "✂️ Crop"),
          ("Rotate", "\U0001F501 Rotate"), ("Compress", "\U0001F5DC️ Compress"),
          ("PDF", "\U0001F4C4 Images to PDF"),
          ("PDFPages", "\U0001F4D1 PDF to Images")]


def _pick(name):
    st.session_state["tool"] = name


def _stem(name):
    return name.rsplit(".", 1)[0]


def _deliver(results, label):
    """results = list of (filename, bytes). One file: direct download. Many: ZIP."""
    if len(results) == 1:
        name, out = results[0]
        st.image(out)
        st.download_button("Download " + name, out, file_name=name)
    else:
        st.success("%d images %s" % (len(results), label))
        st.download_button("Download all (ZIP)", make_zip(results),
                           file_name=label + ".zip", mime="application/zip")


def _batch(files, suffix, label, work):
    """Run work(bytes) on every file and name each output after its real format."""
    try:
        results = []
        for f in files:
            out = work(f.getvalue())
            results.append(("%s%s.%s" % (_stem(f.name), suffix, extension_of(out)), out))
    except (OSError, ValueError) as e:
        st.error("Could not process the image: %s" % e)
        return
    _deliver(results, label)


def _crop(files):
    first = files[0]
    if len(files) > 1:
        st.info("Crop works on one image at a time. Using: " + first.name)
    data = first.getvalue()
    with Image.open(io.BytesIO(data)) as im:
        width, height = im.size
    st.caption("Image size: %d x %d" % (width, height))
    c1, c2, c3, c4 = st.columns(4)
    left = c1.number_input("Left", 0, width - 1, 0)
    top = c2.number_input("Top", 0, height - 1, 0)
    right = c3.number_input("Right", 1, width, width)
    bottom = c4.number_input("Bottom", 1, height, height)
    if st.button("Crop image", type="primary"):
        if right <= left or bottom <= top:
            st.error("Right must be greater than Left, and Bottom greater than Top.")
        else:
            _batch([first], "_cropped", "cropped",
                   lambda d: image_tools.crop_image(d, int(left), int(top), int(right), int(bottom)))


def _pdf_pages(pdf_file):
    """PDF to images: render every page of one PDF as PNG or JPEG."""
    if pdf_file is None:
        empty("Upload a PDF to extract its pages as images.")
        return
    data = pdf_file.getvalue()
    try:
        count = pdf_page_count(data)
    except (ValueError, RuntimeError) as e:
        st.error("Could not read the PDF: %s" % e)
        return
    st.caption("%s: %d page(s)" % (pdf_file.name, count))
    c1, c2 = st.columns(2)
    fmt = c1.selectbox("Image format", ["PNG", "JPEG"])
    dpi = c2.slider("Quality (DPI)", 72, 300, 150)
    if st.button("Extract pages", type="primary"):
        try:
            with st.spinner("Rendering pages..."):
                pages = pdf_to_images(data, fmt, dpi)
        except (ValueError, RuntimeError) as e:
            st.error("Could not extract pages: %s" % e)
            return
        stem = _stem(pdf_file.name)
        results = [("%s_%s" % (stem, name), img) for name, img in pages]
        if len(results) > 1:
            st.image(results[0][1], caption="Preview: page 1")
        _deliver(results, "pdf_pages")


def render():
    page_header("Image Tools", "Convert, resize, crop, rotate and compress. Your original files stay unchanged.")
    active = st.session_state.setdefault("tool", "Convert")
    cols = st.columns(len(_TOOLS))
    cols[0].markdown("<span class='pp-chip-marker'></span>", unsafe_allow_html=True)
    for col, (name, label) in zip(cols, _TOOLS):
        col.button(label, key="tool_" + name, on_click=_pick, args=(name,),
                   type="primary" if active == name else "secondary", use_container_width=True)

    left, right = st.columns([1, 1.3], gap="large")
    with left:
        if active == "PDFPages":
            pdf_file = st.file_uploader("Upload a PDF", type=["pdf"], key="pdf_up")
            files = None
        else:
            pdf_file = None
            files = st.file_uploader("Upload image(s)", type=TYPES, accept_multiple_files=True)
    with right:
        if active == "PDFPages":
            _pdf_pages(pdf_file)
            return
        if not files:
            empty("Upload one or more images to use the selected tool.")
            return
        if not all([is_valid(f) for f in files]):
            return
        if active == "Convert":
            target = st.selectbox("Convert to", ["PNG", "JPEG", "WEBP"])
            if st.button("Convert now", type="primary"):
                _batch(files, "", "converted", lambda d: image_tools.convert_format(d, target))
        elif active == "Resize":
            c1, c2 = st.columns(2)
            w = c1.number_input("Width", 1, 8000, 800)
            h = c2.number_input("Height", 1, 8000, 600)
            if st.button("Resize now", type="primary"):
                _batch(files, "_resized", "resized", lambda d: image_tools.resize_image(d, int(w), int(h)))
        elif active == "Crop":
            _crop(files)
        elif active == "Rotate":
            deg = st.selectbox("Rotate (clockwise)", [90, 180, 270])
            if st.button("Rotate now", type="primary"):
                _batch(files, "_rotated", "rotated", lambda d: image_tools.rotate_image(d, deg))
        elif active == "Compress":
            quality = st.slider("JPEG quality", 10, 95, 70)
            if st.button("Compress now", type="primary"):
                before = sum(len(f.getvalue()) for f in files)
                after = []

                def work(d):
                    out = image_tools.compress_image(d, quality)
                    after.append(len(out))
                    return out

                _batch(files, "_compressed", "compressed", work)
                show("<div class='pp-meta'>Before: %s bytes &rarr; After: %s bytes</div>"
                     % (format(before, ","), format(sum(after), ",")))
        else:
            if st.button("Create PDF", type="primary"):
                pdf = image_tools.images_to_pdf([f.getvalue() for f in files])
                st.download_button("Download PDF", pdf, file_name="images.pdf", mime="application/pdf")
    st.button("Want to remove hidden data? Open Protect →", key="to_protect", on_click=go, args=("Protect",))
