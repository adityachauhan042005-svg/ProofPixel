"""Protect page: make a copy without metadata and show what changed."""
import streamlit as st

from modules.metadata import extract_metadata, strip_metadata
from ui.components import TYPES, empty, esc, go, is_valid, page_header, show


def _status_card(title, meta):
    gps = "Present" if meta["gps"] else "Not found"
    return ("<div class='pp-card2'><div class='pp-ct'>%s</div>"
            "<div class='pp-kv'><span>EXIF fields</span><b>%d</b></div>"
            "<div class='pp-kv'><span>GPS location</span><b>%s</b></div></div>"
            % (esc(title), len(meta["tags"]), gps))


def render():
    page_header("Protect: remove metadata",
                "Creates a new copy without EXIF/GPS data. Your original stays unchanged.")
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        up = st.file_uploader("Upload image", type=TYPES, key="prot")
        clicked = up is not None and st.button("Remove metadata", type="primary")
    with right:
        if up is None:
            empty("Upload an image to create a clean copy.")
        elif is_valid(up):
            data = up.getvalue()
            show(_status_card("Original", extract_metadata(data)))
            if clicked:
                try:
                    clean = strip_metadata(data)
                except (OSError, ValueError) as e:
                    st.error("Could not create a clean copy: %s" % e)
                    return
                show(_status_card("Clean copy", extract_metadata(clean)))
                st.success("Clean copy created.")
                st.download_button("Download clean copy", clean, file_name="clean_" + up.name)
            show("<div class='pp-lim'>This checks EXIF and GPS only. It does not hide anything visible "
                 "in the picture, and saving a copy may re-compress the image.</div>")
    st.button("Check a file on the Verify page →", key="to_verify", on_click=go, args=("Verify",))
