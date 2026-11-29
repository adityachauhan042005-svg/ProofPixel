import streamlit as st

from modules import library
from ui.components import TYPES, chips, empty, page_header, show
from views.report_lookup import report_lookup_section

_SECTIONS = [("Cases", "\U0001F4C1 Cases"), ("Lookup", "\U0001F9FE Report lookup"),
             ("Search", "\U0001F50E Search library")]


def library_page():
    page_header("Cases and Library", "Group images into cases, look up reports and search saved fingerprints.")
    active = chips("library_tool", _SECTIONS, [1.2, 1.4, 1.4, 2])
    if active == "Lookup":
        report_lookup_section()
    elif active == "Search":
        _search_section()
    else:
        _cases_section()


def _cases_section():
    show("<div class='pp-lim'>%s</div>" % library.LIMITATION)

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
        empty("No cases yet. Create one above.")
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


def _search_section():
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
