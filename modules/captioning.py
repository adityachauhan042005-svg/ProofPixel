"""Caption / alt text suggestion using BLIP. A draft for a person to check."""
import io
from functools import lru_cache

from PIL import Image, ImageOps

MODEL_ID = "Salesforce/blip-image-captioning-base"
LIMITATION = ("Machine-written draft from the BLIP model. It can be wrong or miss important things. "
              "Check and edit it before use. It is not evidence about authenticity.")


@lru_cache(maxsize=1)
def _load():
    from transformers import BlipForConditionalGeneration, BlipProcessor
    return (BlipProcessor.from_pretrained(MODEL_ID),
            BlipForConditionalGeneration.from_pretrained(MODEL_ID))


def _generate(image):
    processor, model = _load()
    output = model.generate(**processor(images=image, return_tensors="pt"), max_new_tokens=40)
    return processor.decode(output[0], skip_special_tokens=True)


def suggest_caption(data, generate=None):
    """Return a one-sentence draft. Raises RuntimeError if the model cannot be used."""
    with Image.open(io.BytesIO(data)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    try:
        text = (generate or _generate)(image).strip()
    except (ImportError, OSError, RuntimeError) as error:
        raise RuntimeError(f"Caption model is not available: {error}") from error
    if not text:
        raise RuntimeError("The model returned no caption.")
    return text[0].upper() + text[1:].rstrip(".") + "."
