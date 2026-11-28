"""Verify page: upload one image, run all checks, read the evidence cards, download the PDF report."""
import streamlit as st

from modules.forensics import error_level_analysis
from modules.hashing import sha256_hex
from modules.report_generator import build_pdf
from modules.upload_validator import ValidationError
from services.analysis_service import run_all
from ui.components import TYPES, empty, esc, page_header, pill, show


def _hash_card(f):
    mismatch = ("<div class='pp-lim'>File extension does not match actual content type.</div>"
                if f["extension_mismatch"] else "")
    return ("<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>Hash (SHA-256)</span>" + pill("ok")
            + "</div><div class='pp-sum'>Computed from the exact file bytes.</div>"
            "<div class='pp-code'>" + esc(f["sha256"]) + "</div>"
            "<div class='pp-lim'>Identifies this exact file only. It does not prove authorship or truth.</div>"
            + mismatch + "</div>")


def _finding_card(fd):
    limit = "<div class='pp-lim'>" + esc(fd["limitation"]) + "</div>" if fd["limitation"] else ""
    return ("<div class='pp-card2'><div class='pp-row'><span class='pp-ct'>" + esc(fd["module"]) + "</span>"
            + pill(fd["status"]) + "</div><div class='pp-sum'>" + esc(fd["summary"]) + "</div>" + limit + "</div>")


def _ela_section(report_id):
    """Optional manipulation check. The heatmap is shown only for the report it was made for."""
    show("<div class='pp-h2 pp-h3'>Manipulation indicators</div>"
         "<div class='pp-meta'>Optional ELA heatmap. It is shown here only and is not part of the PDF report.</div>")
    if st.button("\U0001F525 Run manipulation check (ELA heatmap)", key="run_ela"):
        st.session_state.pop("ela", None)
        try:
            with st.spinner("Running ELA..."):
                st.session_state["ela"] = error_level_analysis(st.session_state["image"])
                st.session_state["ela_for"] = report_id
        except Exception as e:  # an optional check must not break the page
            st.error("ELA could not run: %s" % e)
    ela = st.session_state.get("ela")
    if ela and st.session_state.get("ela_for") == report_id:
        show(_finding_card(ela))
        a, b = st.columns(2)
        a.image(ela["heatmap"], caption="ELA heatmap", use_container_width=True)
        b.image(ela["overlay"], caption="Overlay on image", use_container_width=True)
        with st.expander("Details: ELA"):
            st.json(ela["details"])


def render():
    page_header("Verify an image", "Upload one image to run all checks.")
    left, right = st.columns([1, 1.5], gap="large")
    with left:
        up = st.file_uploader("Upload an image", type=TYPES)
        use_ai = st.checkbox("Run AI-image detector (slow the first time: model download)", value=True)
        if up is not None:
            data = up.getvalue()
            old = st.session_state.get("result")
            # never show an old result next to a different file
            if old and old["file"]["sha256"] != sha256_hex(data):
                st.session_state.pop("result")
            if st.button("Analyse", type="primary"):
                try:
                    with st.spinner("Analysing..."):
                        st.session_state["result"] = run_all(data, up.name, run_ai=use_ai)
                        st.session_state["image"] = data
                except ValidationError as e:
                    st.session_state.pop("result", None)
                    st.error("Rejected: %s" % e)
        res = st.session_state.get("result")
        if res:
            img = st.session_state["image"]
            f = res["file"]
            st.image(img, use_container_width=True)
            show("<div class='pp-file'><b>%s</b><br>%s &middot; %sx%s &middot; %s KB</div>"
                 % (esc(f["original_name"]), esc(f["format"]), f["width"], f["height"], f["size_bytes"] // 1024))
            st.download_button("Download PDF report", build_pdf(res, img),
                               file_name="ProofPixel_%s.pdf" % res["report_id"], mime="application/pdf")
    with right:
        res = st.session_state.get("result")
        if not res:
            empty("Results will appear here after you upload an image and press Analyse.")
            return
        tone = "warn" if "possible AI" in res["overall"] else "info"
        show("<div class='pp-overall %s'><b>Overall:</b> %s</div>" % (tone, esc(res["overall"])))
        show("<div class='pp-meta'>Report ID <b>%s</b> &middot; Analysed %s</div>"
             % (esc(res["report_id"]), esc(res["analysed_at"])))
        show(_hash_card(res["file"]))
        for fd in res["findings"]:
            show(_finding_card(fd))
            if fd["details"]:
                with st.expander("Details: " + str(fd["module"])):
                    st.json(fd["details"])
        _ela_section(res["report_id"])
