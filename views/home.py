"""Home page: hero, clickable check cards, how it works, and quick links to every tool."""
import streamlit as st

from ui.components import go, show

# Floating cards beside the hero. Each one opens the methodology page.
_CHECKS = [("\U0001F511", "Hash", "Exact file fingerprint"),
           ("\U0001F3F7️", "Metadata", "Camera, date, software"),
           ("\U0001F6E1️", "Provenance", "Content Credentials"),
           ("✨", "AI detector", "An indicator, never a verdict")]
_STEPS = [("1", "Upload", "Add a JPG, PNG or WEBP image."),
          ("2", "Analyse", "Each check runs independently."),
          ("3", "Report", "Read each result and download a PDF.")]
# (icon, title, text, page key)
_TOOLS = [("✅", "Verify", "Run all checks and get a PDF report.", "Verify"),
          ("\U0001F6E0️", "Image Tools", "Convert, resize, crop, compress and PDF tools.", "Image Tools"),
          ("\U0001F500", "Compare", "See where two images differ.", "Compare"),
          ("\U0001F512", "Protect", "Privacy scan, metadata removal and watermark.", "Protect"),
          ("\U0001F4DA", "Library", "Cases, report lookup and image search.", "Library")]


def render():
    left, right = st.columns([1.15, 0.85], gap="large")
    with left:
        show("<div class='pp-badge'>&#10024; Evidence, not verdicts</div>"
             "<div class='pp-hero-h'>Evidence first.<br><span class='pp-grad'>Verdicts never.</span></div>"
             "<div class='pp-lead'>ProofPixel runs separate checks on an image and tells you plainly "
             "what each result does and does not prove.</div>")
        b1, b2 = st.columns(2)
        b1.button("Verify an image →", type="primary", on_click=go, args=("Verify",),
                  key="cta_verify", use_container_width=True)
        b2.button("Read the methodology", on_click=go, args=("Help / Methodology",),
                  key="cta_help", use_container_width=True)
        show("<div class='pp-checks'><span>&#10003; 4 separate checks</span>"
             "<span>&#10003; PDF evidence report</span><span>&#10003; Runs locally</span></div>")
    with right:
        show("<span class='pp-float-marker'></span><div class='pp-demo-tag'>The checks (tap to learn more)</div>")
        for icon, title, text in _CHECKS:
            st.button("%s  **%s**  ·  %s" % (icon, title, text), key="check_" + title,
                      on_click=go, args=("Help / Methodology",), use_container_width=True)

    show("<div class='pp-h2 pp-center'>How it works</div><div class='pp-grid3'>" + "".join(
        "<div class='pp-card pp-step'><div class='pp-num'>%s</div><b>%s</b><span>%s</span></div>" % step
        for step in _STEPS) + "</div>")

    show("<div class='pp-h2 pp-center'>Explore the tools</div>")
    for col, (icon, title, text, target) in zip(st.columns(len(_TOOLS), gap="small"), _TOOLS):
        with col:
            show("<span class='pp-tool-marker'></span>")
            st.button(icon, key="icon_" + target, help="Open " + title, on_click=go, args=(target,))
            show("<div class='pp-card pp-tool'><h4>%s</h4><p>%s</p></div>" % (title, text))
            st.button("Open " + title, key="open_" + target, type="primary", on_click=go,
                      args=(target,), use_container_width=True)
