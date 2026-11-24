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
