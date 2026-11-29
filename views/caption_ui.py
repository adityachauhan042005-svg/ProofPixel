import streamlit as st

from modules.captioning import LIMITATION, suggest_caption


def caption_section(report_id, image_bytes):
    st.markdown("**Caption / alt text**")
    st.caption(LIMITATION + " The first run downloads a large model (internet needed).")
    if st.button("Suggest caption", key="run_caption"):
        try:
            with st.spinner("Writing a caption..."):
                st.session_state["caption"] = (report_id, suggest_caption(image_bytes))
        except Exception as error:  # an optional tool must not break the page
            st.error(str(error))
    saved = st.session_state.get("caption")
    if saved and saved[0] == report_id:
        st.text_area("Draft (edit before use)", saved[1], key=f"caption_text_{report_id}")
