"""App-wide settings and limits."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
OUTPUT_DIR = BASE_DIR / "data" / "outputs"

MAX_FILE_SIZE_MB = 10
ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

APP_VERSION = "1.0.0"

# AI detector. VERIFY the model licence + model card before using in final submission.
AI_MODEL_NAME = "haywoodsloan/ai-image-detector-deploy"
