"""Measure movement between consecutive frames during holds. A still hold reads ~0.00; anything larger means
something is moving (fine during an animation, a defect during a hold: viewers see it as the screen shaking).

usage: uv run -q --python 3.12 --with pillow python -I stillness.py <film.mp4> <t1> <t2> ...     (needs ffmpeg on PATH)
Pick times in the middle of holds, one or two per scene. The bottom caption band is ignored.
A time is MOVING when two or more of its nine frame pairs differ; a single spike is a video keyframe and is ignored.
"""
import sys, subprocess, tempfile, glob
from PIL import Image, ImageChops, ImageStat
mp4, times = sys.argv[1], sys.argv[2:]
LIMIT = 0.03   # compression noise on a still frame reads up to about 0.02
for t in times:
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ffmpeg", "-v", "error", "-ss", t, "-i", mp4, "-frames:v", "10", f"{d}/f_%02d.png"], check=True)
        ims = [Image.open(f).convert("L") for f in sorted(glob.glob(f"{d}/f_*.png"))]
        ims = [i.crop((0, 0, i.width, int(i.height * 0.87))) for i in ims]
        diffs = [ImageStat.Stat(ImageChops.difference(a, b)).mean[0] for a, b in zip(ims, ims[1:])]
        if not diffs:
            print(f"{t:>7} s  no frames there (past the end of the film?)"); continue
        # One large difference among ten frames is the encoder starting a new keyframe, not movement on screen.
        # Real movement (a drifting zoom, an animation) changes every frame, so ask for at least two.
        over = sum(d > LIMIT for d in diffs); med = sorted(diffs)[len(diffs) // 2]
        print(f"{t:>7} s  frame-to-frame difference: median {med:.4f}, max {max(diffs):.4f}, {over} of {len(diffs)} over {LIMIT}"
              f"  {'MOVING' if over >= 2 else 'still'}")
