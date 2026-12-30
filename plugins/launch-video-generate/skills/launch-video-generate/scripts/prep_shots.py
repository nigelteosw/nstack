"""Scale UI screenshots once to the film's window size (Lanczos), so the browser never resamples them
(browser resampling of a screenshot shimmers and softens text).

usage: uv run --python 3.12 --with pillow python -I prep_shots.py <shots dir> name[:crop_top] [name[:crop_top] ...] [--w 1600 --h 760]
  name is a file in <shots dir> (jpg/png); writes s_<stem>.png next to it and prints the scale factor k.
  A point (x, y) in the source screenshot lands at window pixel (x*k, (y-crop_top)*k); add the window's
  left/top on the 1920x1080 canvas to place rings and labels.
"""
import sys, os
from PIL import Image
args = sys.argv[1:]; W, H = 1600, 760
USAGE = "usage: prep_shots.py <shots dir> name[:crop_top] [name[:crop_top] ...] [--w 1600 --h 760]"
try:
    if "--w" in args: i = args.index("--w"); W = int(args[i + 1]); del args[i:i + 2]
    if "--h" in args: i = args.index("--h"); H = int(args[i + 1]); del args[i:i + 2]
except (IndexError, ValueError): sys.exit(USAGE + "\n--w and --h each take a whole number of pixels")
if len(args) < 2 or not os.path.isdir(args[0]): sys.exit(USAGE + "\ngive an existing folder and at least one screenshot in it")
d, seen = args[0], {}
for a in args[1:]:
    name, _, top = a.partition(":")
    if not (top or "0").isdigit(): sys.exit(f"{a}: crop_top must be a whole number of pixels from the top of the screenshot")
    top = int(top or 0)
    if not os.path.isfile(os.path.join(d, name)): sys.exit(f"{name}: no such file in {d}")
    out = os.path.join(d, "s_" + os.path.splitext(name)[0] + ".png")
    if out in seen: sys.exit(f"{name} and {seen[out]} would both be written to {out}; rename one")
    seen[out] = name
    im = Image.open(os.path.join(d, name)).convert("RGB"); k = W / im.width; h = round(H / k)
    if top + h > im.height: sys.exit(f"{name}: the crop needs rows {top}..{top + h} but the screenshot is only {im.height} px tall. "
                                     f"Use a crop_top of at most {max(im.height - h, 0)}, a taller screenshot, or a smaller --h.")
    im.crop((0, top, im.width, top + h)).resize((W, H), Image.LANCZOS).save(out)
    print(f"{out}  k={k:.4f}  source rows {top}..{top + h} of {im.height}")
