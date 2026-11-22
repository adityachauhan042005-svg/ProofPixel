# ProofPixel

AI-powered digital media intelligence platform (image-first): verify authenticity & provenance,
compare images, protect privacy, and generate reports. Minor project.

> ProofPixel never labels an image simply "real" or "fake". It shows separate evidence + limitations.

## Features (Version 1 + 1.1)
- Upload validation (JPG/PNG/WEBP), SHA-256 + perceptual hash
- Metadata (EXIF) viewer
- AI-image detector (pretrained Hugging Face model)
- C2PA / Content Credentials check (optional library)
- Results dashboard + downloadable PDF report
- Image tools (convert, resize, rotate, compress, images→PDF)
- Image compare (overlay + difference)
- Metadata removal (new copy)

## Setup (Windows)
```bash
git clone <repo-url>
cd ProofPixel
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# optional (AI detector + C2PA):
pip install torch transformers c2pa-python
streamlit run app.py
```

## Tests
```bash
pytest -q
```

## Structure
- `app.py` Streamlit UI (Person 2)
- `modules/` analysis + tools (one responsibility per file)
- `services/analysis_service.py` coordinates modules
- `tests/` pytest tests

## Limitations
See the Help / Methodology page in the app. Scores are not probabilities; missing
metadata/C2PA is not proof of manipulation.

## Team
- Person 1: backend/analysis modules
- Person 2: UI, tools, reports
