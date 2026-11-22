"""C2PA / Content Credentials check (Blueprint A4). Owner: Person 1.

c2pa-python is optional. If it is missing or fails, we report 'unavailable'
(NEVER invent history, and 'no credential' does not mean 'fake').
"""
import json
import os
import tempfile

from modules.result import make_result

LIMIT = ("Absence of a Content Credential does not mean the image is fake or AI-generated; "
         "it only means no supported credential was found to verify.")


def analyse_provenance(data: bytes, filename: str = "image.jpg"):
    try:
        import c2pa  # type: ignore
    except Exception:
        return make_result("Provenance (C2PA)", "unavailable",
                           "C2PA library not installed; provenance could not be checked.",
                           {}, LIMIT)

    suffix = os.path.splitext(filename)[1] or ".jpg"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        tmp.write(data)
        tmp.close()
        try:
            reader = c2pa.Reader(tmp.name)
            manifest_json = reader.json()
            manifest = json.loads(manifest_json)
        except Exception as e:
            msg = str(e).lower()
            if "no" in msg and ("manifest" in msg or "claim" in msg or "jumbf" in msg):
                return make_result("Provenance (C2PA)", "inconclusive",
                                   "No Content Credential found in this file.", {}, LIMIT)
            return make_result("Provenance (C2PA)", "unavailable",
                               "Could not verify Content Credentials.",
                               {"reason": str(e)[:200]}, LIMIT)
        active = manifest.get("active_manifest", "")
        validation = manifest.get("validation_status", [])
        status_txt = "Validation issues reported." if validation else "No validation issues reported."
        return make_result("Provenance (C2PA)", "ok",
                           f"Content Credential found. {status_txt}",
                           {"active_manifest": active, "validation_status": validation}, LIMIT)
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
