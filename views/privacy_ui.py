import io

import streamlit as st
from PIL import Image, ImageDraw, ImageOps

from ui.components import is_valid
from modules.privacy import (LIMITATION, detect_faces, redact_regions,
                             remove_selected_metadata, scan_metadata_privacy)


def privacy_section():
    st.subheader("Privacy scan")
    upload = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png", "webp"],
                              key="privacy_upload")
    if upload is None:
        st.caption(LIMITATION)
        return
    if not is_valid(upload):
        return
    data = upload.getvalue()
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        findings = scan_metadata_privacy(data)
    except Exception as error:
        st.error(f"Could not read this image: {error}")
        return
    stem = upload.name.rsplit(".", 1)[0]
    file_key = f"{upload.name}_{len(data)}"

    st.markdown("**1. Metadata risks**")
    if not findings:
        st.info("None of the listed EXIF fields were found.")
    else:
        st.table([{"Field": f["label"], "Risk": f["risk"], "Value": f["value"]} for f in findings])
        labels = {f["key"]: f["label"] for f in findings}
        chosen = st.multiselect("Groups to remove", list(labels), default=list(labels),
                                format_func=labels.get, key=f"privacy_groups_{file_key}")
        if chosen:
            try:
                cleaned = remove_selected_metadata(data, chosen)
                extension = upload.name.rsplit(".", 1)[-1]
                st.download_button("Download cleaned copy", cleaned,
                                   file_name=f"{stem}_cleaned.{extension}",
                                   mime=upload.type, key="privacy_clean_download")
            except Exception as error:
                st.error(f"Could not make a cleaned copy: {error}")

    st.markdown("**2. Blur or mask areas**")
    faces_key = f"privacy_faces_{file_key}"
    if st.button("Detect faces", key="privacy_detect"):
        try:
            st.session_state[faces_key] = detect_faces(data)
            if not st.session_state[faces_key]:
                st.info("No faces detected. This does not prove there are none.")
        except RuntimeError as error:
            st.warning(f"{error} You can still add a box manually.")
    boxes = list(st.session_state.get(faces_key, []))
    if boxes:
        st.write(f"Faces detected: {len(boxes)}")

    if st.checkbox("Add a manual box", key="privacy_manual"):
        w, h = image.size
        left, right = st.columns(2)
        x = left.number_input("Left (x)", 0, w - 1, 0, key=f"px_{file_key}")
        y = right.number_input("Top (y)", 0, h - 1, 0, key=f"py_{file_key}")
        bw = left.number_input("Width", 1, w, max(1, w // 4), key=f"pw_{file_key}")
        bh = right.number_input("Height", 1, h, max(1, h // 4), key=f"ph_{file_key}")
        boxes.append((int(x), int(y), int(bw), int(bh)))

    mode = st.radio("Method", ["blur", "mask"], horizontal=True, key="privacy_mode")
    preview = image.copy()
    draw = ImageDraw.Draw(preview)
    for x, y, bw, bh in boxes:
        draw.rectangle((x, y, x + bw, y + bh), outline="red", width=max(2, image.width // 300))
    st.image(preview, caption="Preview (red boxes show the selected areas)", width=500)

    if boxes:
        st.download_button("Download redacted PNG", redact_regions(data, boxes, mode),
                           file_name=f"{stem}_redacted.png", mime="image/png",
                           key="privacy_redact_download")
    st.caption(LIMITATION)
