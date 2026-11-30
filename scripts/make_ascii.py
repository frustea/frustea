"""Turn avatar.png into ascii_art.txt (run once; the output is committed).

The avatar is a black-and-white portrait on a saturated yellow backdrop,
so saturation cleanly separates the person from the background.
Darker pixels map to denser characters.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
COLS, ROWS = 44, 25
RAMP = " .,:;~=+*jx%Xk&#@"  # light -> dark

im = Image.open(ROOT / "avatar.png").convert("RGB")
im = im.crop((75, 0, 345, 345)).resize((COLS * 8, ROWS * 16), Image.LANCZOS)

hsv = np.asarray(im.convert("HSV")).astype(float)
person = Image.fromarray(((hsv[..., 1] < 70) * 255).astype("uint8"))
person = np.asarray(person.filter(ImageFilter.GaussianBlur(3))) / 255.0

gray = ImageOps.equalize(im.convert("L"), mask=Image.fromarray(((hsv[..., 1] < 70) * 255).astype("uint8")))
dark = 1 - np.asarray(gray) / 255.0
val = person * (0.08 + 0.92 * dark ** 1.3)

v = np.asarray(Image.fromarray((val * 255).astype("uint8")).resize((COLS, ROWS), Image.BOX)) / 255.0
lines = ["".join(RAMP[min(len(RAMP) - 1, int(x * len(RAMP)))] for x in row).rstrip() for row in v]
(ROOT / "ascii_art.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
