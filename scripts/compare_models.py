import glob
import sys

from PIL import Image
from transformers import pipeline

files = sorted(glob.glob("data/samples/*.*"))
for m in sys.argv[1:]:
    print("\n#####", m)
    try:
        pipe = pipeline("image-classification", model=m)
    except Exception as e:
        print("LOAD FAILED:", str(e)[:150])
        continue
    for f in files:
        preds = pipe(Image.open(f).convert("RGB"))
        print(f, [(p["label"], round(p["score"], 3)) for p in preds])
