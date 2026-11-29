"""Protect page: remove metadata, or add a watermark and creator info. Originals are never changed."""
import streamlit as st
from views.privacy_ui import privacy_section

from modules.metadata import extract_metadata, strip_metadata
from modules.watermark import POSITIONS, add_watermark
from ui.components import TYPES, empty, esc, go, is_valid, page_header, show


def _status_card(title, meta):
    gps = "Present" if meta["gps"] else "Not found"
    return ("<div class='pp-card2'><div class='pp-ct'>%s</div>"
            "<div class='pp-kv'><span>EXIF fields</span><b>%d</b></div>"
            "<div class='pp-kv'><span>GPS location</span><b>%s</b></div></div>"
            % (esc(title), len(meta["tags"]), gps))


def _metadata_section():
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        up = st.file_uploader("Upload image", type=TYPES, key="prot")
        clicked = up is not None and st.button("Remove metadata", type="primary")
    with right:
        if up is None:
            empty("Upload an image to create a clean copy.")
            return
        if not is_valid(up):
            return
        data = up.getvalue()
        show(_status_card("Original", extract_metadata(data)))
        if clicked:
            try:
                clean = strip_metadata(data)
                show(_status_card("Clean copy", extract_metadata(clean)))
                st.success("Clean copy created.")
                st.download_button("Download clean copy", clean, file_name="clean_" + up.name)
            except (OSError, ValueError) as e:
                st.error("Could not create a clean copy: %s" % e)
        show("<div class='pp-lim'>This checks EXIF and GPS only. It does not hide anything visible "
             "in the picture, and saving a copy may re-compress the image.</div>")


def _clear_watermark():
    st.session_state.pop("wm_out", None)


def _watermark_section():
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        # changing either file removes the old result
        up = st.file_uploader("Upload image to watermark", type=TYPES, key="wm_up", on_change=_clear_watermark)
        text = st.text_input("Watermark text", "ProofPixel")
        position = st.selectbox("Position", POSITIONS, index=4)
        opacity = st.slider("Opacity", 0.1, 1.0, 0.5)
        size = st.slider("Size (% of width)", 2, 20, 6)
        creator = st.text_input("Creator name (saved in metadata, optional)")
        copyright_text = st.text_input("Copyright text (saved in metadata, optional)")
        logo = st.file_uploader("Logo image (optional)", type=TYPES, key="wm_logo", on_change=_clear_watermark)
        clicked = up is not None and st.button("Apply watermark", type="primary")
    with right:
        if clicked:
            _clear_watermark()
            if is_valid(up) and (logo is None or is_valid(logo)):
                try:
                    st.session_state["wm_out"] = add_watermark(
                        up.getvalue(), text, position, opacity, size,
                        logo_bytes=logo.getvalue() if logo else None,
                        creator=creator, copyright_text=copyright_text)
                    st.session_state["wm_name"] = "watermarked_" + up.name.rsplit(".", 1)[0] + ".png"
                except Exception as e:
                    st.error("Could not apply watermark: %s" % e)
        out = st.session_state.get("wm_out")
        if out and up is not None:
            st.image(out, use_container_width=True)
            st.download_button("Download watermarked copy", out,
                               file_name=st.session_state.get("wm_name", "watermarked.png"), mime="image/png")
        else:
            empty("Upload an image and press Apply watermark to see the result.")
        show("<div class='pp-lim'>Watermarking supports attribution but cannot guarantee copy protection.</div>")


# (section name, button label)
_SECTIONS = [("Metadata", "\U0001F9F9 Remove metadata"), ("Watermark", "\U0001F4A7 Watermark"), ("Privacy", "\U0001F512 Privacy scan")]


def _pick(name):
    st.session_state["protect_tool"] = name


def render():
    page_header("Protect", "Creates new copies. Your original stays unchanged.")
    active = st.session_state.setdefault("protect_tool", "Metadata")
    cols = st.columns([1.3, 1.3, 1.3, 2.1])
    cols[0].markdown("<span class='pp-chip-marker'></span>", unsafe_allow_html=True)
    for col, (name, label) in zip(cols, _SECTIONS):
        col.button(label, key="protect_" + name, on_click=_pick, args=(name,),
                   type="primary" if active == name else "secondary", use_container_width=True)
    if active == "Watermark":
        _watermark_section()
    elif active == "Privacy":
        privacy_section()
    else:
        _metadata_section()
    st.button("Check a file on the Verify page →", key="to_verify", on_click=go, args=("Verify",))
