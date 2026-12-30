#!/bin/sh
# Find where a music track ends, and suggest the END argument for mix_music.sh.
# usage: music_profile.sh <music.mp3>
M="$1"
[ -f "$M" ] || { echo "usage: music_profile.sh <music file>  (file not found)"; exit 1; }
python3 - "$M" <<'PY'
import subprocess, sys, re
m = sys.argv[1]
def run(*a): return subprocess.run(a, capture_output=True, text=True)
try: dur = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", m).stdout)
except ValueError: sys.exit(f"could not read {m} as audio (ffprobe gave no duration)")
e = run("ffmpeg", "-hide_banner", "-nostats", "-i", m, "-af", "ebur128", "-f", "null", "-").stderr
found = re.findall(r"^ +I: +(-?[\d.]+) LUFS", e, re.M)
if not found: sys.exit(f"could not measure the loudness of {m} (no audio stream, or the track is silent)")
lufs = found[-1]
if float(lufs) < -50: sys.exit(f"{m} is silent ({lufs} LUFS); nothing to profile")
s = run("ffmpeg", "-hide_banner", "-nostats", "-i", m, "-af", "silencedetect=n=-30dB:d=0.25", "-f", "null", "-").stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", s)]
fades = bool(starts) and starts[-1] > dur * 0.6
print(f"duration {dur:.1f} s, loudness {lufs} LUFS")
if fades:
    quiet = starts[-1]
    print(f"the track goes quiet at about {quiet:.1f} s (level falls below -30 dB from there)")
    # END is not a cut point: mix_music.sh plays the track up to END + 0.3 s. One second before the track goes quiet is
    # inside the decay of the final hit, so the hit itself plays in full and only the last, quietest part of its tail is faded.
    print(f"suggested END for mix_music.sh: {max(quiet - 1.0, 1.0):.1f}  (inside the final hit's decay; the hit plays in full, the mix fades the last 0.5 s)")
    print("If the track ends on a long fade instead of a hit, pick END by ear or use an earlier phrase ending.")
else:
    print("the track stays loud to its last moment: it has no ring-out to land on the end card")
    print(f"suggested END for mix_music.sh: {max(dur - 0.3, 1.0):.1f}  (the end of the file; the mix fades the last 0.5 s). Better: pick an earlier phrase ending by ear.")
PY
