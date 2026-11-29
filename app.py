"""ProofPixel - Streamlit router. Owner: Person 2.
Only sets up the page, loads the style, draws the navbar and opens the chosen view.
Run:  python -m streamlit run app.py
"""
import streamlit as st

from ui.components import current_page, footer, load_css, navbar
from views import compare, help, home, image_tools, library, protect, verify

# page key -> render function. A new page = one line here + one line in NAV_ITEMS.
PAGES = {
    "Home": home.render,
    "Verify": verify.render,
    "Image Tools": image_tools.render,
    "Compare": compare.render,
    "Protect": protect.render,
    "Library": library.library_page,
    "Help / Methodology": help.render,
}

st.set_page_config(page_title="ProofPixel", page_icon="\U0001F50D", layout="wide")
load_css()
page = current_page()
navbar(page)
PAGES.get(page, home.render)()
footer()
