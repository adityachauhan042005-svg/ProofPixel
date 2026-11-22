"""Coordinates all analysis modules. Owner: Person 1.
UI (Person 2) ONLY calls run_all()."""
import datetime
import uuid

from config.settings import APP_VERSION
from modules.ai_detector import analyse_ai
from modules.hashing import perceptual_hash, sha256_hex
from modules.metadata import analyse_metadata
from modules.provenance import analyse_provenance
from modules.upload_validator import validate_image
from modules.result import make_result


def run_all(data: bytes, filename: str, run_ai: bool = True) -> dict:
    """Validate + run every module independently. Returns a dict the UI/report can use."""
    info = validate_image(data, filename)  # raises ValidationError on bad files
    info["sha256"] = sha256_hex(data)
    info["phash"] = perceptual_hash(data)

    findings = []
    for name, fn in [("metadata", lambda: analyse_metadata(data)),
                     ("provenance", lambda: analyse_provenance(data, filename)),
                     ("ai", (lambda: analyse_ai(data)) if run_ai else
                      (lambda: make_result("AI-image detector", "unavailable",
                                           "Skipped by user.", {}, "")))]:
        try:
            findings.append(fn())
        except Exception as e:  # one module crashing must not kill the others
            findings.append(make_result(name, "error", "Module crashed.", {"reason": str(e)[:200]}))

    return {
        "report_id": uuid.uuid4().hex[:12].upper(),
        "analysed_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "app_version": APP_VERSION,
        "file": info,
        "findings": findings,
        "overall": overall_summary(findings),
    }


def overall_summary(findings: list[dict]) -> str:
    """Never says 'real' or 'fake'."""
    statuses = {f["status"] for f in findings}
    if "error" in statuses:
        return "Some checks failed. Treat results as incomplete."
    ai = next((f for f in findings if f["module"].startswith("AI")), None)
    if ai and ai["status"] == "ok" and "artificial" in ai["summary"].lower():
        return "Indicators of possible AI generation found. Not conclusive; see limitations."
    if statuses <= {"inconclusive", "unavailable"}:
        return "Inconclusive. No supported evidence available."
    return "No strong indicators found by the selected checks. This is not proof of authenticity."
