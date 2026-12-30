#!/bin/sh
# Build a review pack for a reviewer that cannot play video (another model, or a person skimming):
# timestamped 2x2 contact sheets, one frame every 1.5 s, plus the script and scene times.
# usage: review_pack.sh <film dir> <rendered.mp4>
FILM="$1"; MP4="$2"; OUT="$FILM/review"
[ -f "$MP4" ] && [ -f "$FILM/index.html" ] || { echo "usage: review_pack.sh <film dir> <rendered.mp4>  (film dir must be built, mp4 must exist)"; exit 1; }
rm -rf "$OUT"; mkdir -p "$OUT"
ffmpeg -v error -i "$MP4" -vf "fps=2/3,scale=960:-1,drawtext=text='%{pts\:hms}':x=14:y=12:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.7:boxborderw=8,tile=2x2" -q:v 3 "$OUT/sheet_%02d.jpg" 2>/dev/null \
  || ffmpeg -v error -i "$MP4" -vf "fps=2/3,scale=960:-1,tile=2x2" -q:v 3 "$OUT/sheet_%02d.jpg"   # ffmpeg built without drawtext
ls "$OUT"/sheet_*.jpg >/dev/null 2>&1 || { echo "review pack failed: no frames could be read from $MP4"; exit 1; }
python3 - "$FILM" "$MP4" <<'PY'
import json, re, sys
film, mp4 = sys.argv[1:3]
T = json.loads(re.search(r"const T = (\{.*?\});", open(f"{film}/index.html").read(), re.S).group(1))
spec = json.load(open(f"{film}/src/film.json"))
open(f"{film}/review/REVIEW_PACK.md", "w").write("\n".join([
 "# Film review pack", "", f"Film: {mp4}", "Frames: review/sheet_NN.jpg, 2x2 grids read left to right then down, 1.5 s apart, each stamped with its time when the ffmpeg build allows (otherwise sheet 1 starts at 0 s).",
 "", "## Scene start times (s)", json.dumps({k: v for k, v in T.items() if isinstance(v, (int, float))}),
 "", "## Narration start times (s)", json.dumps(T["vo"]), "", "## Narration and captions", json.dumps(spec["lines"], indent=1)]))
PY
[ $? -eq 0 ] || { echo "review pack failed: could not write REVIEW_PACK.md"; exit 1; }
ls "$OUT"
