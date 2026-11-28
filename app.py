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
from modules.forensics import error_level_analysis
from modules.watermark import POSITIONS as WM_POSITIONS, add_watermark
from services.analysis_service import run_all

st.set_page_config(page_title="ProofPixel", page_icon="🔍", layout="wide")

from pathlib import Path as _P
st.markdown("<style>" + (_P(__file__).parent / "ui" / "style.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)

STATUS_ICON = {"ok": "🟢", "inconclusive": "🟡", "unavailable": "⚪", "error": "🔴"}

def _go(target):
    st.session_state["nav"] = target


if "nav" not in st.session_state:
    st.session_state["nav"] = "Home"
page = st.session_state["nav"]
_NAV_ITEMS = [("Home", "Home"), ("Verify", "Verify"), ("Image Tools", "Image Tools"),
              ("Compare", "Compare"), ("Protect", "Protect"), ("Help / Methodology", "Help")]
_cols = st.columns([2.4, 0.8, 0.8, 1.15, 1.0, 0.9, 0.7])
_cols[0].markdown("<span id='pp-nav-marker'></span><div class='pp-brand'><span class='pp-logo'>&#10003;</span>ProofPixel</div>", unsafe_allow_html=True)
for _c, (_key, _label) in zip(_cols[1:], _NAV_ITEMS):
    _c.button(_label, key="nav_" + _key, on_click=_go, args=(_key,),
              type="primary" if page == _key else "secondary", use_container_width=True)

def make_zip(items):
    """items = list of (filename, bytes). Returns ZIP file bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in items:
            z.writestr(name, data)
    return buf.getvalue()


# ---------------------------------------------------------------- Home
if page == "Home":
    hl, hr = st.columns([1.1, 1], gap="large")
    with hl:
        st.markdown(
            "<div class='pp-badge'>&#10024; Evidence, not verdicts</div>"
            "<div class='pp-hero-h'>Know where an image <span class='pp-grad'>really comes from.</span></div>"
            "<div class='pp-lead'>ProofPixel checks the file fingerprint, camera metadata, Content Credentials and AI signals, "
            "then shows each result with its limits. No fake real or fake score.</div>",
            unsafe_allow_html=True,
        )
        b1, b2, _sp = st.columns([1.15, 1, 1.1])
        b1.button("Verify an image", type="primary", on_click=_go, args=("Verify",), key="cta_verify")
        b2.button("How it works", on_click=_go, args=("Help / Methodology",), key="cta_help")
        st.markdown(
            "<div class='pp-checks'><span>&#10003; 4 independent checks</span><span>&#10003; PDF evidence report</span>"
            "<span>&#10003; Runs locally</span></div>",
            unsafe_allow_html=True,
        )
    with hr:
        st.markdown(
            "<div class='pp-demo'><div class='pp-demo-tag'>Example result</div>"
            "<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>Hash (SHA-256)</span><span class='pp-pill ok'>OK</span></div>"
            "<div class='pp-sum'>Fingerprint of the exact file bytes.</div></div>"
            "<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>Metadata (EXIF)</span><span class='pp-pill ok'>OK</span></div>"
            "<div class='pp-sum'>Camera and date found.</div></div>"
            "<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>C2PA Content Credentials</span><span class='pp-pill inc'>Inconclusive</span></div>"
            "<div class='pp-sum'>No credential found. This is not proof of anything.</div></div>"
            "<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>AI-image detector</span><span class='pp-pill ok'>OK</span></div>"
            "<div class='pp-sum'>Raw model score, an indicator only.</div></div></div>",
            unsafe_allow_html=True,
        )
    st.markdown(
        "<div class='pp-h2'>Four checks, one clear picture</div>"
        "<div class='pp-lead' style='margin-top:.2rem'>Each check is separate evidence, with its own limitation.</div>"
        "<div class='pp-grid'>"
        "<div class='pp-card'><div class='pp-ic i1'>#</div><h4>Hash</h4><p>SHA-256 and perceptual hash identify the exact file and look-alikes.</p></div>"
        "<div class='pp-card'><div class='pp-ic i2'>&#127991;</div><h4>Metadata</h4><p>Camera, date and software tags. Missing data is not proof of editing.</p></div>"
        "<div class='pp-card'><div class='pp-ic i3'>&#128737;</div><h4>Provenance</h4><p>C2PA Content Credentials, when present and verifiable.</p></div>"
        "<div class='pp-card'><div class='pp-ic i4'>&#10024;</div><h4>AI detector</h4><p>A raw model score, clearly marked as an indicator only.</p></div>"
        "</div>"
        "<div class='pp-foot'><span>Team ProofPixel (CSE_043) &middot; Aditya and Sumit Dwivedi &middot; Delhi Technical Campus &middot; ES-451</span>"
        "<span>Evidence, not verdicts.</span></div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------- Verify
elif page == "Verify":
    import html as _h
    st.markdown("<div class='pp-h1'>Verify an image</div><div class='pp-lead' style='margin-top:.3rem'>Upload one image to run all checks.</div>", unsafe_allow_html=True)
    left, right = st.columns([1, 1.5], gap="large")
    with left:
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
            f = res["file"]
            st.image(img, use_container_width=True)
            st.markdown(
                f"<div class='pp-file'><b>{_h.escape(str(f['original_name']))}</b><br>"
                f"{_h.escape(str(f['format']))} &middot; {f['width']}x{f['height']} &middot; {f['size_bytes'] // 1024} KB</div>",
                unsafe_allow_html=True,
            )
            pdf = build_pdf(res, img)
            st.download_button("Download PDF report", pdf, file_name=f"ProofPixel_{res['report_id']}.pdf", mime="application/pdf")
    res = st.session_state.get("result")
    with right:
        if not res:
            st.markdown("<div class='pp-empty'>Results will appear here after you upload an image and press Analyse.</div>", unsafe_allow_html=True)
        else:
            f = res["file"]
            tone = "warn" if "possible AI" in res["overall"] else "info"
            st.markdown(f"<div class='pp-overall {tone}'><b>Overall:</b> {_h.escape(str(res['overall']))}</div>", unsafe_allow_html=True)
            st.markdown(
                f"<div class='pp-meta'>Report ID <b>{_h.escape(str(res['report_id']))}</b> &middot; Analysed {_h.escape(str(res['analysed_at']))}</div>",
                unsafe_allow_html=True,
            )
            mism = "<div class='pp-lim'>File extension does not match actual content type.</div>" if f["extension_mismatch"] else ""
            st.markdown(
                "<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>Hash (SHA-256)</span><span class='pp-pill ok'>OK</span></div>"
                "<div class='pp-sum'>Computed from the exact file bytes.</div>"
                f"<div class='pp-code'>{_h.escape(str(f['sha256']))}</div>"
                "<div class='pp-lim'>Identifies this exact file only. It does not prove authorship or truth.</div>"
                f"{mism}</div>",
                unsafe_allow_html=True,
            )
            for fd in res["findings"]:
                cls = {"ok": "ok", "inconclusive": "inc", "unavailable": "na", "error": "err"}.get(fd["status"], "na")
                lim = f"<div class='pp-lim'>{_h.escape(str(fd['limitation']))}</div>" if fd["limitation"] else ""
                st.markdown(
                    f"<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>{_h.escape(str(fd['module']))}</span>"
                    f"<span class='pp-pill {cls}'>{_h.escape(str(fd['status']))}</span></div>"
                    f"<div class='pp-sum'>{_h.escape(str(fd['summary']))}</div>{lim}</div>",
                    unsafe_allow_html=True,
                )
                if fd["details"]:
                    with st.expander("Details: " + str(fd["module"])):
                        st.json(fd["details"])
            st.markdown("<div class='pp-h2' style='font-size:1.3rem;margin-top:1.2rem'>Manipulation indicators</div>", unsafe_allow_html=True)
            if st.button("Run manipulation check (ELA heatmap)", key="run_ela"):
                with st.spinner("Running ELA..."):
                    st.session_state["ela"] = error_level_analysis(st.session_state["image"])
                    st.session_state["ela_for"] = res["report_id"]
            ela = st.session_state.get("ela")
            if ela and st.session_state.get("ela_for") == res["report_id"]:
                ela_cls = "ok" if ela["status"] == "ok" else "inc"
                st.markdown(
                    f"<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>{_h.escape(ela['module'])}</span>"
                    f"<span class='pp-pill {ela_cls}'>{_h.escape(ela['status'])}</span></div>"
                    f"<div class='pp-sum'>{_h.escape(ela['summary'])}</div>"
                    f"<div class='pp-lim'>{_h.escape(ela['limitation'])}</div></div>",
                    unsafe_allow_html=True,
                )
                ela_a, ela_b = st.columns(2)
                ela_a.image(ela["heatmap"], caption="ELA heatmap")
                ela_b.image(ela["overlay"], caption="Overlay on image")
                with st.expander("Details: ELA"):
                    st.json(ela["details"])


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
    st.markdown("<div class='pp-h1'>Protect</div><div class='pp-lead' style='margin-top:.3rem'>Creates NEW copies. Your original stays unchanged.</div>", unsafe_allow_html=True)
    tab_meta, tab_wm = st.tabs(["Remove metadata", "Watermark"])
    with tab_meta:
        up = st.file_uploader("Upload image", type=["jpg", "jpeg", "png", "webp"], key="prot")
        if up and st.button("Remove metadata"):
            clean = strip_metadata(up.getvalue())
            st.success("Metadata removed from the copy.")
            st.download_button("Download clean copy", clean, file_name=f"clean_{up.name}")
    with tab_wm:
        wup = st.file_uploader("Upload image to watermark", type=["jpg", "jpeg", "png", "webp"], key="wm_up")
        wtext = st.text_input("Watermark text", "ProofPixel")
        w1, w2, w3 = st.columns(3)
        wpos = w1.selectbox("Position", WM_POSITIONS, index=4)
        wop = w2.slider("Opacity", 0.1, 1.0, 0.5)
        wsize = w3.slider("Size (% of width)", 2, 20, 6)
        wcreator = st.text_input("Creator name (saved in metadata, optional)")
        wcopy = st.text_input("Copyright text (saved in metadata, optional)")
        wlogo = st.file_uploader("Logo image (optional)", type=["png", "jpg", "jpeg", "webp"], key="wm_logo")
        if wup and st.button("Apply watermark", type="primary"):
            try:
                st.session_state["wm_out"] = add_watermark(
                    wup.getvalue(), wtext, wpos, wop, wsize,
                    logo_bytes=wlogo.getvalue() if wlogo else None,
                    creator=wcreator, copyright_text=wcopy)
                st.session_state["wm_name"] = "watermarked_" + wup.name.rsplit(".", 1)[0] + ".png"
            except Exception as e:
                st.session_state.pop("wm_out", None)
                st.error(f"Could not apply watermark: {e}")
        if st.session_state.get("wm_out"):
            st.image(st.session_state["wm_out"], use_container_width=True)
            st.download_button("Download watermarked copy", st.session_state["wm_out"],
                               file_name=st.session_state.get("wm_name", "watermarked.png"), mime="image/png")
        st.caption("Watermarking supports attribution but cannot guarantee copy protection.")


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
