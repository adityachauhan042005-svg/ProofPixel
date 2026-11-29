"""Rule-based explanation assistant (offline). It explains results and gives no verdict."""

STATUS_TEXT = {
    "ok": "The check ran and produced a result. 'ok' does not mean the image is genuine.",
    "inconclusive": "The check ran but could not support a clear reading either way.",
    "unavailable": "There was nothing to check or the check was not available. This is not a bad sign by itself.",
    "error": "The check failed to run, so it tells nothing about the image.",
}

# (words looked for in the module name, plain explanation)
TOPICS = [
    (("c2pa", "provenance"), "C2PA provenance is a signed history that some cameras and tools attach. "
                             "Many genuine images have none."),
    (("metadata", "exif"), "Metadata is information stored inside the file, such as device or date. "
                           "It can be missing, removed or edited."),
    (("ai",), "The AI-image detector is a model that gives an indicator. It can be wrong in both directions "
              "and was tried on only a few images by this team."),
    (("hash",), "A hash is a fingerprint. It helps compare files but does not prove who made them."),
]

QUESTIONS = {
    "Is this image real or fake?":
        "ProofPixel does not decide that. It shows separate pieces of evidence with their limits. "
        "Check the original source and context before drawing a conclusion.",
    "What does SHA-256 tell me?":
        "It identifies the exact file bytes. Any change to the file gives a different value. "
        "It does not prove authorship or truth.",
    "Why is metadata or C2PA missing?":
        "Many apps and websites remove it, and many cameras never add C2PA. Missing data alone proves nothing.",
    "What should I do next?":
        "Ask for the original file, look for the earliest source, compare with trusted reference images "
        "and do not accuse anyone based on this report alone.",
}


def _topic(name):
    words = name.lower().replace("-", " ").replace("/", " ").replace("(", " ").replace(")", " ").split()
    for keys, text in TOPICS:
        if any(key in words for key in keys):
            return text
    return ""


def explain_finding(finding):
    status = str(finding.get("status", "")).lower()
    parts = [_topic(str(finding.get("module", ""))),
             STATUS_TEXT.get(status, "The status of this check is unknown.")]
    return " ".join(p for p in parts if p)


def explain_result(result):
    """Return [(module name, explanation)] for every finding."""
    return [(str(fd.get("module", "Check")), explain_finding(fd)) for fd in result.get("findings", [])]
