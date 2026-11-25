"""ProofPixel - Streamlit UI. Owner: Person 2.
The UI only CALLS service/module functions; no analysis logic here.
Run:  streamlit run app.py
"""
import io
import zipfile
from PIL import Image
import streamlit as st

from modules import comparison, image_tools
from modules.metadata import strip_metadata
from modules.report_generator import build_pdf
from modules.upload_validator import ValidationError
from services.analysis_service import run_all

st.set_page_config(page_title="ProofPixel", page_icon="🔍", layout="wide")

from pathlib import Path as _P
st.markdown("<style>" + (_P(__file__).parent / "ui" / "style.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)

STATUS_ICON = {"ok": "🟢", "inconclusive": "🟡", "unavailable": "⚪", "error": "🔴"}

page = st.sidebar.radio("ProofPixel", ["Home", "Verify", "Image Tools", "Compare", "Protect", "Help / Methodology"])
st.sidebar.caption("Image-first media intelligence. Evidence, not verdicts.")

def make_zip(items):
    """items = list of (filename, bytes). Returns ZIP file bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in items:
            z.writestr(name, data)
    return buf.getvalue()


# ---------------------------------------------------------------- Home
if page == "Home":
    st.title("🔍 ProofPixel")
    st.subheader("AI-Powered Digital Media Intelligence, Authenticity & Protection")
    st.write("Verify, understand and document digital images, then protect and work with them.")
    st.info("Supported: JPG, PNG, WEBP (max 10 MB). ProofPixel never says an image is simply "
            "'real' or 'fake'. It shows separate evidence and limitations.")
    st.markdown("**Workflow:** Upload → Analyse → Compare → Protect → Document")
    st.caption("Minor Project by <@1 ka naam> and <@2 ka naam>")


# ---------------------------------------------------------------- Verify
elif page == "Verify":
    st.title("Upload & Analysis")
    up = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png", "webp"])
    use_ai = st.checkbox("Run AI-image detector (slow the first time: model download)", value=True)

    if up is not None:
        data = up.getvalue()
        if st.button("Analyse", type="primary"):
            try:
                with st.spinner("Analysing..."):
                    st.session_state["result"] = run_all(data, up.name, run_ai=use_ai)
                    st.session_state["image"] = data
            except ValidationError as e:
                st.session_state.pop("result", None)
                st.error(f"Rejected: {e}")

    res = st.session_state.get("result")
    if res:
        img = st.session_state["image"]
        c1, c2 = st.columns([1, 2])
        with c1:
            st.image(img, caption=res["file"]["original_name"], use_container_width=True)
        with c2:
            f = res["file"]
            st.markdown(f"**Report ID:** `{res['report_id']}`  \n**Analysed:** {res['analysed_at']}")
            st.markdown(f"**Format:** {f['format']} | **Size:** {f['width']}x{f['height']} | {f['size_bytes']} bytes")
            st.markdown("**SHA-256:**")
            st.code(f["sha256"])
            if f["extension_mismatch"]:
                st.warning("File extension does not match actual content type.")
            st.success(f"**Overall:** {res['overall']}")

        st.subheader("Results by verification layer")
        cols = st.columns(len(res["findings"]))
        for col, fd in zip(cols, res["findings"]):
            with col:
                with st.container(border=True):
                    st.markdown(f"### {STATUS_ICON.get(fd['status'], '')} {fd['module']}")
                    st.caption(f"Status: {fd['status']}")
                    st.write(fd["summary"])
                    if fd["details"]:
                        with st.expander("Details"):
                            st.json(fd["details"])
                    if fd["limitation"]:
                        st.caption("⚠️ " + fd["limitation"])

        pdf = build_pdf(res, img)
        st.download_button("📄 Download PDF report", pdf,
                           file_name=f"ProofPixel_{res['report_id']}.pdf", mime="application/pdf")


# ---------------------------------------------------------------- Image Tools
elif page == "Image Tools":
    st.title("Image Tools")
    files = st.file_uploader("Upload image(s)", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
    tool = st.selectbox("Tool", ["Convert format", "Resize", "Crop", "Rotate", "Compress", "Images → PDF"])
    if files:
        first = files[0].getvalue()
        if tool == "Convert format":
            target = st.selectbox("Convert to", ["PNG", "JPEG", "WEBP"])
            if st.button("Convert"):
                results = []
                for f in files:
                    data = f.getvalue()
                    out = image_tools.convert_format(data, target)
                    base = f.name.rsplit(".", 1)[0]
                    results.append((f"{base}.{target.lower()}", out))
                if len(results) == 1:
                    st.image(results[0][1])
                    st.download_button("Download", results[0][1], file_name=results[0][0])
                else:
                    st.success(f"{len(results)} images converted")
                    st.download_button("Download all (ZIP)", make_zip(results), file_name="converted.zip", mime="application/zip")
        elif tool == "Resize":
            w = st.number_input("Width", 1, 8000, 800)
            h = st.number_input("Height", 1, 8000, 600)
            if st.button("Resize"):
                results = []
                for f in files:
                    out = image_tools.resize_image(f.getvalue(), int(w), int(h))
                    base = f.name.rsplit(".", 1)[0]
                    results.append((f"{base}_resized.png", out))
                if len(results) == 1:
                    st.image(results[0][1])
                    st.download_button("Download", results[0][1], file_name=results[0][0])
                else:
                    st.success(f"{len(results)} images resized")
                    st.download_button("Download all (ZIP)", make_zip(results), file_name="resized.zip", mime="application/zip")
        elif tool == "Crop":
            im = Image.open(io.BytesIO(first))
            st.caption(f"Image size: {im.width} x {im.height}")
            left = st.number_input("Left", 0, im.width - 1, 0)
            top = st.number_input("Top", 0, im.height - 1, 0)
            right = st.number_input("Right", 1, im.width, im.width)
            bottom = st.number_input("Bottom", 1, im.height, im.height)
            if st.button("Crop"):
                if right <= left or bottom <= top:
                    st.error("Right must be greater than Left, and Bottom greater than Top.")
                else:
                    out = image_tools.crop_image(first, int(left), int(top), int(right), int(bottom))
                    st.image(out)
                    st.download_button("Download", out, file_name="cropped.png")
        elif tool == "Rotate":
            deg = st.selectbox("Rotate (clockwise)", [90, 180, 270])
            if st.button("Rotate"):
                results = []
                for f in files:
                    out = image_tools.rotate_image(f.getvalue(), deg)
                    base = f.name.rsplit(".", 1)[0]
                    results.append((f"{base}_rotated.png", out))
                if len(results) == 1:
                    st.image(results[0][1])
                    st.download_button("Download", results[0][1], file_name=results[0][0])
                else:
                    st.success(f"{len(results)} images rotated")
                    st.download_button("Download all (ZIP)", make_zip(results), file_name="rotated.zip", mime="application/zip")
        elif tool == "Compress":
            q = st.slider("JPEG quality", 10, 95, 70)
            results = []
            total_before = 0
            total_after = 0
            for f in files:
                data = f.getvalue()
                out = image_tools.compress_image(data, q)
                base = f.name.rsplit(".", 1)[0]
                results.append((f"{base}_compressed.jpg", out))
                total_before += len(data)
                total_after += len(out)
            st.write(f"Before: {total_before:,} bytes → After: {total_after:,} bytes")
            if len(results) == 1:
                st.image(results[0][1])
                st.download_button("Download", results[0][1], file_name=results[0][0])
            else:
                st.success(f"{len(results)} images compressed")
                st.download_button("Download all (ZIP)", make_zip(results), file_name="compressed.zip", mime="application/zip")
        elif tool == "Images → PDF":
            if st.button("Create PDF"):
                pdf = image_tools.images_to_pdf([f.getvalue() for f in files])
                st.download_button("Download PDF", pdf, file_name="images.pdf", mime="application/pdf")


# ---------------------------------------------------------------- Compare
elif page == "Compare":
    st.title("Compare two images")
    ca, cb = st.columns(2)
    fa = ca.file_uploader("Image A", type=["jpg", "jpeg", "png", "webp"], key="a")
    fb = cb.file_uploader("Image B", type=["jpg", "jpeg", "png", "webp"], key="b")
    if fa and fb:
        a, b = fa.getvalue(), fb.getvalue()
        ca.image(a, use_container_width=True)
        cb.image(b, use_container_width=True)
        op = st.slider("Overlay opacity (B over A)", 0.0, 1.0, 0.5)
        o1, o2 = st.columns(2)
        o1.image(comparison.overlay(a, b, op), caption="Overlay", use_container_width=True)
        o2.image(comparison.difference(a, b), caption="Difference (amplified)", use_container_width=True)
        st.json(comparison.compare_summary(a, b))


# ---------------------------------------------------------------- Protect
elif page == "Protect":
    st.title("Protect: remove metadata")
    st.caption("Creates a NEW copy without EXIF/GPS. Your original stays unchanged.")
    up = st.file_uploader("Upload image", type=["jpg", "jpeg", "png", "webp"], key="prot")
    if up and st.button("Remove metadata"):
        clean = strip_metadata(up.getvalue())
        st.success("Metadata removed from the copy.")
        st.download_button("Download clean copy", clean, file_name=f"clean_{up.name}")


# ---------------------------------------------------------------- Help
else:
    st.title("Help / Methodology")
    st.markdown(
        "ProofPixel never says an image is simply **real** or **fake**. "
        "It shows separate pieces of evidence, each with its own limitation."
    )

    st.subheader("How to use")
    st.markdown("""
1. Open **Verify** and upload an image (JPG, PNG or WEBP).
2. Choose which checks to run (the AI detector is optional and slower).
3. Read each result card: summary, details and limitation.
4. Download the PDF report to keep the evidence.
""")

    st.subheader("What each check does")
    with st.expander("Hash (SHA-256)", expanded=True):
        st.markdown("""
**Does:** creates a fingerprint of the exact file bytes.
**Use:** check if two files are byte-for-byte identical.
**Limitation:** any change (resize, re-save, screenshot) gives a different hash. It does not prove who made the image or whether it is true.
""")
    with st.expander("Metadata (EXIF)", expanded=True):
        st.markdown("""
**Does:** reads camera, date, software and GPS fields if present.
**Limitation:** missing metadata is *not* proof of editing, because many apps strip it. Metadata can also be edited or faked.
""")
    with st.expander("Provenance (C2PA Content Credentials)", expanded=True):
        st.markdown("""
**Does:** looks for signed Content Credentials that record how an image was made or edited.
**Limitation:** no credential does *not* mean the image is fake. Most images today carry none, and credentials are lost when metadata is stripped.
""")
    with st.expander("AI-image detector", expanded=True):
                st.markdown("""
**Does:** runs a pretrained model (haywoodsloan/ai-image-detector-deploy, Apache-2.0) that gives a raw score for "real" vs "artificial".
**Limitation:** the score is *not* a probability, and the detector can be wrong in both directions.

**Our small test (5 images, same images for all models):**
- The first model we tried (Organika/sdxl-detector) labelled all 3 AI images as "human" (false negatives), even with very high scores.
- We compared 3 models and chose the one that got 4 of 5 images right.
- It flagged a screenshot as AI (false positive), and screenshot results were inconsistent, so it is unreliable on screenshots.
- This is a small comparison, **not an accuracy claim**. The ground truth of the AI images was not independently verified. Details are in `docs/evaluation.md`.
""")

    st.subheader("Image tools")
    st.markdown("Convert, resize, crop, rotate, compress and combine images into a PDF. Several images can be processed at once and downloaded as a ZIP.")

    st.subheader("General limitations")
    st.markdown("""
- Compressed, resized, cropped or screenshotted images reduce the accuracy of every check.
- Checks are independent evidence, not a verdict.
- ProofPixel supports investigation; it must not be used alone to accuse anyone.
""")

    st.subheader("Privacy")
    st.markdown("Uploads are handled only to run the checks you request and are not used to train any model.")
