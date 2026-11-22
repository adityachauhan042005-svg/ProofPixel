"""AI-generated image assessment (Blueprint A2). Owner: Person 1.

Uses ONE pretrained detector through Hugging Face `transformers`.
If torch/transformers are not installed the app still works and
returns status 'unavailable'.
"""
import io

from PIL import Image

from config.settings import AI_MODEL_NAME
from modules.result import make_result

LIMIT = ("The score is a raw model output, NOT a calibrated probability that the image is fake. "
         "Results can be wrong for compressed, resized, cropped or screenshotted images "
         "and for image types the model was not trained on.")

_pipe = None


def _load():
    global _pipe
    if _pipe is None:
        from transformers import pipeline  # imported lazily (heavy)
        _pipe = pipeline("image-classification", model=AI_MODEL_NAME)
    return _pipe


def analyse_ai(data: bytes):
    try:
        pipe = _load()
    except Exception as e:  # missing libs / no internet / model error
        return make_result("AI-image detector", "unavailable",
                           "Detector not available in this environment.",
                           {"reason": str(e)[:200], "model": AI_MODEL_NAME}, LIMIT)
    try:
        with Image.open(io.BytesIO(data)) as img:
            preds = pipe(img.convert("RGB"))
    except Exception as e:
        return make_result("AI-image detector", "error", "Detector failed.",
                           {"reason": str(e)[:200]}, LIMIT)

    top = max(preds, key=lambda p: p["score"])
    details = {"model": AI_MODEL_NAME,
               "predictions": [{"label": p["label"], "score": round(p["score"], 4)} for p in preds]}
    # Inconclusive band: avoid over-claiming when the model is unsure
    if top["score"] < 0.75:
        return make_result("AI-image detector", "inconclusive",
                           "Model output is uncertain (top score below 0.75).", details, LIMIT)
    return make_result("AI-image detector", "ok",
                       f"Model leans '{top['label']}' (raw score {top['score']:.2f}). "
                       "This is an indicator, not proof.", details, LIMIT)
