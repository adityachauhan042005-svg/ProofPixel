"""Help / Methodology page."""
import streamlit as st

from ui.components import go, page_header, show

# (icon, title, does, limitation)
_CHECKS = [
    ("\U0001F511", "Hash (SHA-256)", "Creates a fingerprint of the exact file bytes, to check if two files are identical.",
     "Any change (resize, re-save, screenshot) gives a different hash. It does not prove who made the image or whether it is true."),
    ("\U0001F3F7️", "Metadata (EXIF)", "Reads camera, date, software and GPS fields if present.",
     "Missing metadata is not proof of editing, because many apps strip it. Metadata can also be edited or faked."),
    ("\U0001F6E1️", "Provenance (C2PA)", "Looks for Content Credentials that record how an image was made or edited.",
     "No credential does not mean the image is fake. Most images carry none, and credentials can be lost when metadata is stripped."),
    ("✨", "AI-image detector", "Runs a pretrained model (haywoodsloan/ai-image-detector-deploy, Apache-2.0) that gives a raw score for real vs artificial.",
     "The score is not a probability, and the detector can be wrong in both directions."),
]


def render():
    page_header("Help / Methodology",
                "ProofPixel never says an image is simply real or fake. Each piece of evidence has its own limitation.")
    st.subheader("How to use")
    st.markdown("""
1. Open **Verify** and upload an image (JPG, PNG or WEBP).
2. Choose whether to run the AI detector (it is optional and slower), then press **Analyse**.
3. Read each result card: summary, details and limitation.
4. Download the PDF report to keep the evidence.
""")
    st.button("Try it on the Verify page →", type="primary", key="help_verify", on_click=go, args=("Verify",))

    st.subheader("What each check does")
    for icon, title, does, limit in _CHECKS:
        with st.expander("%s %s" % (icon, title), expanded=True):
            show("<div class='pp-sum'>%s</div><div class='pp-lim'>%s</div>" % (does, limit))

    with st.expander("\U0001F525 Manipulation indicators (ELA, optional)", expanded=True):
        show("<div class='pp-sum'>Re-saves the image as JPEG and shows where the re-save error differs, as a heatmap. "
             "Run it from the Verify page after Analyse. It is not included in the PDF report.</div>"
             "<div class='pp-lim'>ELA is an indicator, not proof of editing. Compression, resizing, screenshots and "
             "re-saving also change error levels. Results are most meaningful for JPEG files, and the threshold is "
             "not calibrated.</div>")

    st.subheader("More tools on the Verify page")
    st.markdown("""
- **Explain:** offline, rule-based help text. It is not a chatbot and gives no verdict.
- **Caption:** a machine-written draft from the BLIP model. It can be wrong, so check and edit it. It is not evidence about authenticity. The first run downloads a large model.
- **Similarity:** compares the image with reference images you upload, using perceptual hashes. A similar result is an indicator, not proof that two files are related. It is not part of the PDF report.
""")

    st.subheader("Our small detector test (5 images, same images for all models)")
    st.markdown("""
- The first model we tried (Organika/sdxl-detector) labelled all 3 AI images as "human", even with very high scores.
- We compared 3 models and chose the one that got 4 of 5 images right.
- It flagged a screenshot as AI (false positive), and screenshot results were inconsistent, so it is unreliable on screenshots.
- This is a small comparison, **not an accuracy claim**. The ground truth of the AI images was not independently verified. Details are in `docs/evaluation.md`.
""")

    st.subheader("Image tools")
    st.markdown("Convert, resize, crop, rotate, compress, combine images into a PDF, or turn PDF pages into images. "
                "Several tools accept many images and give a ZIP; crop works on one image.")
    st.button("Open Image Tools →", key="help_tools", on_click=go, args=("Image Tools",))

    st.subheader("Protect")
    st.markdown("Remove metadata from a copy, or add a text or logo watermark with optional creator and "
                "copyright details. Watermarking supports attribution but cannot guarantee copy protection.")
    st.markdown("**Privacy scan** lists sensitive EXIF fields, removes the ones you choose, and can blur or mask areas. "
                "Face detection can miss faces, and visible content must be checked by a person.")
    st.button("Open Protect \u2192", key="help_protect", on_click=go, args=("Protect",))

    st.subheader("Library and report lookup")
    st.markdown("Group images into cases and search them by fingerprint. Each PDF report has a QR code; paste its text "
                "or the Report ID on the Library page. Lookup works only on the computer that made the report. "
                "A match does not prove the PDF was not edited or that the image is true.")
    st.button("Open Library \u2192", key="help_library", on_click=go, args=("Library",))

    st.subheader("General limitations")
    st.markdown("""
- Compressed, resized, cropped or screenshotted images can reduce the reliability of the checks.
- Checks are independent evidence, not a verdict.
- ProofPixel supports investigation; it must not be used alone to accuse anyone.
""")
    st.subheader("Privacy")
    st.markdown("Uploads are used to run what you request and are not used to train any model. "
                "A local database on this computer (data/proofpixel.db) keeps some records: for cases, the case name, "
                "notes, file names and fingerprints; for each PDF report prepared on the Verify page, the report ID, "
                "time, file name, SHA-256 and overall summary. The Library does not store the image files.")
