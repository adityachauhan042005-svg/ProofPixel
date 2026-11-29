"""Shared UI helpers: CSS loader, navigation bar, small HTML builders and file helpers."""
import html
import io
import zipfile
from pathlib import Path

import streamlit as st
from PIL import Image

from modules.upload_validator import ValidationError, validate_image

TYPES = ["jpg", "jpeg", "png", "webp"]
# (page key, button label)
NAV_ITEMS = [("Home", "Home"), ("Verify", "Verify"), ("Image Tools", "Image Tools"),
             ("Compare", "Compare"), ("Protect", "Protect"), ("Library", "Library"), ("Help / Methodology", "Help")]
_PILL_CLASS = {"ok": "ok", "inconclusive": "inc", "unavailable": "na", "error": "err"}
_EXTENSIONS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def load_css():
    css = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")
    st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)


def go(target):
    """Button callback: open another page."""
    st.session_state["nav"] = target


def current_page():
    if "nav" not in st.session_state:
        st.session_state["nav"] = "Home"
    return st.session_state["nav"]


def navbar(page):
    cols = st.columns([2.2, 0.8, 0.8, 1.2, 1.0, 0.9, 0.9, 0.8])
    cols[0].markdown("<span id='pp-nav-marker'></span>", unsafe_allow_html=True)
    cols[0].button("✅ ProofPixel", key="nav_brand", on_click=go, args=("Home",))
    for col, (key, label) in zip(cols[1:], NAV_ITEMS):
        col.button(label, key="nav_" + key, on_click=go, args=(key,),
                   type="primary" if page == key else "secondary", use_container_width=True)


def esc(value):
    return html.escape(str(value))


def show(markup):
    st.markdown(markup, unsafe_allow_html=True)


def pill(status, text=None):
    return "<span class='pp-pill %s'>%s</span>" % (_PILL_CLASS.get(status, "na"), esc(text or status))


def page_header(title, lead):
    show("<div class='pp-h1'>%s</div><div class='pp-lead pp-sublead'>%s</div>" % (esc(title), esc(lead)))


def _set_state(key, value):
    st.session_state[key] = value


def chips(state_key, options, widths=None):
    """A row of pill buttons. options = [(name, label)]. Returns the chosen name."""
    active = st.session_state.setdefault(state_key, options[0][0])
    cols = st.columns(widths or len(options))
    cols[0].markdown("<span class='pp-chip-marker'></span>", unsafe_allow_html=True)
    for col, (name, label) in zip(cols, options):
        col.button(label, key="%s_%s" % (state_key, name), on_click=_set_state, args=(state_key, name),
                   type="primary" if active == name else "secondary", use_container_width=True)
    return active


def empty(text):
    show("<div class='pp-empty'>%s</div>" % esc(text))


def footer():
    show("<div class='pp-foot'><span>Team ProofPixel (CSE_043) &middot; Aditya and Sumit Dwivedi &middot; "
         "Delhi Technical Campus &middot; ES-451</span><span>Evidence, not verdicts.</span></div>")


def is_valid(uploaded):
    """Validate an uploaded file. Shows the reason and returns False if it is rejected."""
    try:
        validate_image(uploaded.getvalue(), uploaded.name)
    except ValidationError as e:
        st.error("%s rejected: %s" % (uploaded.name, e))
        return False
    return True


def extension_of(data):
    """File extension that matches the actual image bytes."""
    with Image.open(io.BytesIO(data)) as img:
        return _EXTENSIONS.get(img.format, "png")


def make_zip(items):
    """items = list of (filename, bytes). Returns ZIP file bytes. Repeated names are numbered."""
    buf = io.BytesIO()
    used = set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in items:
            final, n = name, 2
            while final in used:
                stem, _, ext = name.rpartition(".")
                final = "%s_%d.%s" % (stem, n, ext)
                n += 1
            used.add(final)
            z.writestr(final, data)
    return buf.getvalue()
