import hashlib

import streamlit as st

from modules import report_registry


def report_lookup_section():
    st.subheader("Report lookup")
    st.caption(report_registry.LIMITATION)
    text = st.text_area("Report ID, or the text read from the report's QR code", key="lookup_text")
    if not text.strip():
        return
    record = report_registry.find_report(text)
    if record is None:
        st.warning("No report with this ID is recorded on this computer.")
        return
    st.success("Report found.")
    st.table([{"Field": key, "Value": value} for key, value in record.items()])
    upload = st.file_uploader("Optional: upload the image to compare its SHA-256", key="lookup_file")
    if upload is not None:
        if hashlib.sha256(upload.getvalue()).hexdigest() == record["sha256"]:
            st.success("SHA-256 matches: same file bytes as in the report.")
        else:
            st.error("SHA-256 does not match: these are different file bytes.")
