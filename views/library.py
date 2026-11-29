import streamlit as st

from modules import library
from views.report_lookup import report_lookup_section

TYPES = ["jpg", "jpeg", "png", "webp"]


def library_page():
    st.header("Cases and Library")
    st.caption(library.LIMITATION)

    with st.form("new_case", clear_on_submit=True):
        name = st.text_input("New case name")
        notes = st.text_input("Notes (optional)")
        if st.form_submit_button("Create case"):
            try:
                library.create_case(name, notes)
                st.success("Case created.")
            except ValueError as error:
                st.error(str(error))

    cases = library.list_cases()
    if not cases:
        st.info("No cases yet. Create one above.")
    else:
        by_id = {c["id"]: c for c in cases}
        case_id = st.selectbox("Open case", list(by_id), format_func=lambda i: by_id[i]["name"])
        st.write(f"Created: {by_id[case_id]['created_at']}")
        if by_id[case_id]["notes"]:
            st.text(by_id[case_id]["notes"])

        upload = st.file_uploader("Add an image to this case", type=TYPES, key="library_add")
        if upload is not None and st.button("Save to case"):
            try:
                if library.add_item(case_id, upload.name, upload.getvalue()):
                    st.success("Saved.")
                else:
                    st.info("This file is already in the case.")
            except Exception as error:
                st.error(f"Could not read this image: {error}")

        items = library.list_items(case_id)
        if items:
            st.table([{"File": i["filename"], "Added": i["added_at"],
                       "SHA-256": i["sha256"][:16] + "..."} for i in items])

        if st.checkbox("I want to delete this case", key=f"confirm_{case_id}"):
            if st.button("Delete case"):
                library.delete_case(case_id)
                st.rerun()

    report_lookup_section()

    st.subheader("Search the library")
    query = st.file_uploader("Find an image in saved cases", type=TYPES, key="library_search")
    if query is not None:
        try:
            matches = library.find_matches(query.getvalue())
        except Exception as error:
            st.error(f"Could not read this image: {error}")
            return
        if matches:
            st.table(matches)
        else:
            st.info("No match found in the library.")
