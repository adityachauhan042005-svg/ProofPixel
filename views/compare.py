"""Compare page: overlay, difference image and a readable summary for two images."""
import streamlit as st

from modules import comparison
from ui.components import TYPES, empty, esc, is_valid, page_header, show

_LABELS = [("identical_bytes", "Identical file bytes"), ("size_a", "Size A"), ("size_b", "Size B (compared at size A)"),
           ("bytes_a", "Bytes A"), ("bytes_b", "Bytes B"), ("phash_distance", "Perceptual hash distance"),
           ("mean_pixel_difference", "Mean pixel difference")]


def _summary_card(summary):
    rows = []
    for key, label in _LABELS:
        value = summary[key]
        if isinstance(value, bool):
            value = "Yes" if value else "No"
        rows.append("<div class='pp-kv'><span>%s</span><b>%s</b></div>" % (label, esc(value)))
    return ("<div class='pp-card2'><div class='pp-ct'>Summary</div>" + "".join(rows)
            + "<div class='pp-lim'>%s</div></div>" % esc(summary["note"]))


def render():
    page_header("Compare two images", "See where two images agree and where they differ.")
    ca, cb = st.columns(2, gap="large")
    fa = ca.file_uploader("Image A", type=TYPES, key="a")
    fb = cb.file_uploader("Image B", type=TYPES, key="b")
    if not (fa and fb):
        empty("Upload both images to compare them.")
        return
    if not all([is_valid(fa), is_valid(fb)]):
        return
    a, b = fa.getvalue(), fb.getvalue()
    ca.image(a, use_container_width=True)
    cb.image(b, use_container_width=True)
    opacity = st.slider("Overlay opacity (B over A)", 0.0, 1.0, 0.5)
    o1, o2 = st.columns(2, gap="large")
    o1.image(comparison.overlay(a, b, opacity), caption="Overlay", use_container_width=True)
    o2.image(comparison.difference(a, b), caption="Difference (amplified)", use_container_width=True)
    show(_summary_card(comparison.compare_summary(a, b)))
