# Evaluation of the AI-image detector

Model tested: Organika/sdxl-detector (Hugging Face). Scores are raw model outputs, not probabilities.

| Image | Actual type | Model label | Raw score | Correct? |
|---|---|---|---|---|
| camera.jpg | Phone photo | human | 0.977 | Yes |
| screenshot.png | Screenshot | human | 0.983 | Yes |
| ai.png | AI-generated (downloaded from Google) | human | 0.9985 | No (false negative) |
| ai2.png | AI-generated (downloaded from Google) | human | 0.988 | No (false negative) |
| ai3.png | AI-generated (downloaded from Google) | human | 1.000 | No (false negative) |

## Findings
- The detector labelled all 3 web-downloaded AI images as "human" with very high scores, so a confident score can still be wrong.
- Possible reasons: web compression and resizing, and the model was trained mainly on SDXL-type images.
- Ground truth of the web images is unverified.
- C2PA: none of the sample images carried a Content Credential (result: inconclusive).

## Conclusion
ProofPixel treats the model output only as an indicator and never as a real/fake verdict.

## Model comparison (same 5 images)

| Image | Actual | Organika/sdxl-detector | umm-maybe/AI-image-detector | haywoodsloan/ai-image-detector-deploy |
|---|---|---|---|---|
| camera.jpg | real photo | human 0.977 (correct) | human 0.94 (correct) | real 0.998 (correct) |
| screenshot.png | screenshot, not AI | human 0.983 (correct) | artificial 0.924 (wrong) | artificial 1.000 (wrong, false positive) |
| ai.png | AI | human 0.9985 (wrong) | artificial 0.885 (correct) | artificial 1.000 (correct) |
| ai2.png | AI | human 0.988 (wrong) | human 0.969 (wrong) | artificial 0.997 (correct) |
| ai3.png | AI | human 1.000 (wrong) | human 1.000 (wrong) | artificial 0.999 (correct) |
| Correct | | 2 of 5 | 2 of 5 | 4 of 5 |

## Decision

- Chosen model: haywoodsloan/ai-image-detector-deploy (4 of 5 correct on our test images).
- Known error: a screenshot was flagged as AI (false positive).
- Only 5 images were tested, so this is a small comparison and NOT an accuracy claim. The AI ground truth of the 3 AI images was not independently verified.
- The AI detector result is an indicator, never a verdict.
- Licence: haywoodsloan/ai-image-detector-deploy is released under Apache-2.0 (checked on its Hugging Face model card). Metrics on the model card come from the author's own validation set, not from our 5 test images.
- Screenshots gave inconsistent results (screenshot.png flagged as AI, another screenshot judged real), so the detector is unreliable on screenshots.
