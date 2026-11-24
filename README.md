# ProofPixel

Design of ProofPixel: An AI Content Authenticity and Provenance Verification System.
Image-first Streamlit web app to verify authenticity and provenance, compare images,
protect privacy and generate reports. ES-451 Minor Project, Delhi Technical Campus (Greater Noida), Group CSE_043.

> ProofPixel never labels an image simply "real" or "fake". It shows separate evidence and limitations.

## Features
- Upload validation (JPG/PNG/WEBP), SHA-256 and perceptual hash
- Metadata (EXIF) viewer
- AI-image detector (pretrained Hugging Face model)
- C2PA / Content Credentials check
- Results dashboard and downloadable PDF report
- Image tools (convert, resize, crop, rotate, compress, images to PDF)
- Image compare (overlay and difference)
- Metadata removal (saved as a new copy)

## How it works
Each image goes through independent verification layers. Every layer reports its own status
(ok / inconclusive / unavailable / error) and its own limitation. No single score decides the result.

1. Hashing: SHA-256 (exact file) and perceptual hash (visual similarity)
2. Metadata: EXIF fields, if present
3. Provenance: C2PA Content Credentials, if present
4. AI-image detector: indicator only, never proof

## AI detector model
- Model: `haywoodsloan/ai-image-detector-deploy` (Hugging Face), licence Apache-2.0
- Chosen after comparing 3 models on the same 5 test images (see `docs/evaluation.md`). It got 4 of 5 right.
- This is a small comparison, NOT an accuracy claim. Screenshots gave inconsistent results.
- First run downloads the model (about 781 MB), so the first analysis is slow.

## Setup (Windows)
```bash
git clone https://github.com/adityachauhan042005-svg/ProofPixel.git
cd ProofPixel
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# optional (AI detector + C2PA):
pip install torch transformers c2pa-python
python -m streamlit run app.py
```

## Tests
```bash
python -m pytest -q
```

## Structure
- `app.py` Streamlit UI
- `ui/style.css` and `.streamlit/config.toml` theme
- `modules/` analysis and tools (one responsibility per file)
- `services/analysis_service.py` coordinates the modules
- `config/settings.py` limits and model name
- `tests/` pytest tests
- `docs/evaluation.md` AI detector comparison and decision

## Limitations
- Scores are raw model outputs, not probabilities.
- Missing metadata or C2PA is NOT proof of manipulation; many platforms strip metadata.
- The AI detector can be wrong on screenshots, resized, cropped or compressed images.
- Only 5 images were tested; the AI ground truth of the 3 AI images was not independently verified.
- ProofPixel gives evidence, not a verdict.

## Team (Group CSE_043)
- Aditya Chauhan: repo owner, backend and analysis modules (validation, hashing, metadata, AI detector, C2PA, tests, docs)
- Sumit Dwivedi: UI, image tools, comparison, PDF report, Help page
- Guide: Ms. Kajal Kumari
