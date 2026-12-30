"""Render film narration with Kokoro (local text-to-speech), with pronunciation and pause fixes.

Usage:
  KOKORO_DIR=<folder with kokoro-v1.0.onnx and voices-v1.0.bin> \
  uv run --python 3.12 --with kokoro-onnx==0.6.1 --with soundfile --with scipy --with pyloudnorm \
      python tts.py <film>/src/film.json <film>/assets/vo [--voice af_heart] [--speed 0.95] [--only v03,v07]

film.json holds plain written English in "lines". Never spell acronyms with dots ("A.I."):
each dot becomes a full stop and the voice stops dead inside the phrase.
Per-project pronunciation fixes go in film.json:
  "pronunciations": [["\\bAcmeDB\\b", "Ack-mee D B"]]      # regex, respelling
  "pron_check": {"\\bAcmeDB\\b": "ˈækmi"}                 # regex over written text -> regex the phonemes must match
Writes one WAV per line (48 kHz mono, -18 LUFS), durations.json, texts.json (the words each clip was
recorded from, so build.py can tell when a line changed) and render_report.json.
KOKORO_DIR defaults to ~/.cache/kokoro-onnx.
"""
import argparse, json, os, re, sys
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from kokoro_onnx import Kokoro

MODEL_DIR = os.environ.get("KOKORO_DIR", os.path.expanduser("~/.cache/kokoro-onnx"))

# (pattern, replacement, reason). Applied in order to the written text before phonemising.
SUBS = [
    # Dotted acronyms ("A.I.", "M.C.P.") make espeak emit a full stop after every letter,
    # so Kokoro stops dead inside the phrase. Collapse them to plain capitals.
    (r"\b((?:[A-Z]\.){2,})", lambda m: m.group(1).replace(".", ""), "dotted acronym -> plain capitals"),
]

# Written term -> regex over the phonemes that must match when the term is in the line.
PRON_CHECK = {r"\bAI\b": "eɪˈaɪ", r"\bUI\b": "uːˈaɪ"}

# Longest pause allowed after each mark, and the shortest kept, in seconds.
PAUSE_MAX = {",": 0.18, ";": 0.30, ":": 0.30, "—": 0.25, ".": 0.42, "?": 0.42, "!": 0.42}
PAUSE_MIN = {",": 0.10, ";": 0.15, ":": 0.18, "—": 0.12, ".": 0.26, "?": 0.26, "!": 0.26}
STRAY_MAX = 0.10      # a gap with no punctuation behind it (inside a phrase)
QUIET_DB = -38        # frame RMS this far below the loudest frame counts as silence
FRAME = 0.01
MIN_GAP = 0.10
PRE_ROLL, DECAY, FADE_IN, FADE_OUT, TAIL = 0.03, 0.10, 0.008, 0.06, 0.12
TARGET_LUFS, TRUE_PEAK_DB, OUT_SR = -18.0, -1.5, 48000


def prepare_text(text):
    for pat, rep, _ in SUBS:
        text = re.sub(pat, rep, text)
    return text


def check_pron(written, phonemes):
    return [f"{pat} wanted {frag}" for pat, frag in PRON_CHECK.items()
            if re.search(pat, written) and not re.search(frag, phonemes)]


def quiet_runs(x, sr):
    f = int(FRAME * sr); n = len(x) // f
    rms = np.sqrt((x[: n * f].reshape(n, f) ** 2).mean(1))
    q = rms <= rms.max() * 10 ** (QUIET_DB / 20)
    loud = np.where(~q)[0]
    s0, s1 = loud[0], loud[-1] + 1
    runs, i = [], s0
    while i < s1:
        if q[i]:
            j = i
            while j < s1 and q[j]: j += 1
            if (j - i) * FRAME >= MIN_GAP: runs.append([i * f, j * f])
            i = j
        else:
            i += 1
    return s0 * f, s1 * f, runs


def mark_positions(phonemes):
    """Each inner punctuation mark and its fraction of the way through the spoken phonemes."""
    body = phonemes.rstrip(" .!?,;:")
    spoken = [c for c in body if not c.isspace() and c not in PAUSE_MAX and c not in "ˈˌ"]
    total, seen, out = max(1, len(spoken)), 0, []
    for c in body:
        if c in PAUSE_MAX: out.append((c, seen / total))
        elif not c.isspace() and c not in "ˈˌ": seen += 1
    return out


def shape_pauses(x, sr, phonemes):
    s0, s1, runs = quiet_runs(x, sr)
    span, want, taken, log = s1 - s0, {}, set(), []
    for mark, frac in mark_positions(phonemes):
        est = s0 + frac * span; reach = max(0.35 * sr, 0.12 * span)
        cands = [k for k, (a, b) in enumerate(runs) if k not in taken and abs((a + b) / 2 - est) <= reach]
        if not cands:
            log.append(f"'{mark}' no gap"); continue
        k = max(cands, key=lambda k: runs[k][1] - runs[k][0]); taken.add(k)
        want[k] = (mark, PAUSE_MIN[mark], PAUSE_MAX[mark])
    edits = []
    for k, (a, b) in enumerate(runs):
        mark, lo, hi = want.get(k, ("~", 0.0, STRAY_MAX))
        length = (b - a) / sr; new = min(max(length, lo), hi)
        if abs(new - length) > 0.005:
            edits.append((a, b, int(new * sr)))
        log.append(f"'{mark}' {length:.2f}->{new:.2f}")
    out, cut, xf = [], 0, int(0.005 * sr)
    for a, b, n in edits:
        mid = (a + b) // 2
        if n < b - a:  # shorten: drop the middle of the gap, short crossfade over near-silence
            l, r = a + n // 2, b - (n - n // 2)
            seg_l, seg_r = x[cut:l + xf].copy(), x[r:r + xf].copy()
            ramp = np.linspace(0, 1, xf)
            seg_l[-xf:] = seg_l[-xf:] * (1 - ramp) + seg_r * ramp
            out.append(seg_l); cut = r + xf
        else:          # lengthen: add silence in the middle of the gap
            out += [x[cut:mid], np.zeros(n - (b - a), dtype=x.dtype)]; cut = mid
    out.append(x[cut:])
    return np.concatenate(out), log


def finish(x, sr):
    s0, s1, _ = quiet_runs(x, sr)
    a = max(0, s0 - int(PRE_ROLL * sr)); b = min(len(x), s1 + int(DECAY * sr))
    y = x[a:b].astype(np.float64)
    fi, fo = int(FADE_IN * sr), int(FADE_OUT * sr)
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    y = np.concatenate([y, np.zeros(int(TAIL * sr))])
    y = resample_poly(y, OUT_SR, sr)
    gain = TARGET_LUFS - pyln.Meter(OUT_SR).integrated_loudness(y)
    y *= 10 ** (gain / 20)
    ceil = 10 ** ((TRUE_PEAK_DB - 0.3) / 20)
    for _ in range(4):  # smooth look-ahead limiter: gain dips over ~6 ms around a peak, no clipping
        env = np.abs(resample_poly(y, 4, 1)).reshape(-1, 4).max(1)[: len(y)]
        need = np.minimum(1.0, ceil / np.maximum(env, 1e-9))
        if need.min() >= 1.0: break
        w = int(0.006 * OUT_SR) | 1
        g = uniform_filter1d(minimum_filter1d(need, 2 * w), w)
        y = y * np.minimum(g, 1.0)
    tp = 20 * np.log10(np.abs(resample_poly(y, 4, 1)).max() + 1e-12)
    return y.astype(np.float32), round(gain, 2), round(tp, 2)


def render(k, text, voice, speed):
    said = prepare_text(text)
    ph = k.tokenizer.phonemize(said, "en-us")
    raw, sr = k.create(ph, voice=voice, speed=speed, is_phonemes=True, trim=False)
    shaped, log = shape_pauses(raw, sr, ph)
    y, gain, tp = finish(shaped, sr)
    return y, dict(said=said, phonemes=ph, pauses=log, gain_db=gain, true_peak_db=tp,
                   pron_warnings=check_pron(text, ph))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("outdir")
    ap.add_argument("--voice"); ap.add_argument("--speed", type=float)
    ap.add_argument("--only", help="comma-separated ids")
    a = ap.parse_args()
    spec = json.load(open(a.spec)); os.makedirs(a.outdir, exist_ok=True)
    SUBS.extend((pat, rep, "project rule") for pat, rep in spec.get("pronunciations", []))
    PRON_CHECK.update(spec.get("pron_check", {}))
    lines = spec["lines"]
    if isinstance(lines, dict):  # film.json form: {"v01": ["caption chunk", "caption chunk"], ...}
        lines = [{"id": k, "text": " ".join(v) if isinstance(v, list) else v} for k, v in lines.items()]
    voice, speed = a.voice or spec.get("voice", "af_heart"), a.speed or spec.get("speed", 1.0)
    gone = [f for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin") if not os.path.exists(f"{MODEL_DIR}/{f}")]
    if gone: sys.exit(f"voice model not found: {', '.join(gone)} missing from {MODEL_DIR}. Set KOKORO_DIR to the folder "
                      "that holds them (see 'What you need' in SKILL.md for where to get them).")
    only = a.only.split(",") if a.only else None
    unknown = [i for i in only or [] if i not in {l["id"] for l in lines}]
    if unknown: sys.exit(f"--only names clips that are not in film.json: {', '.join(unknown)}")
    k = Kokoro(f"{MODEL_DIR}/kokoro-v1.0.onnx", f"{MODEL_DIR}/voices-v1.0.bin")
    dpath, tpath, rpath = (f"{a.outdir}/{n}.json" for n in ("durations", "texts", "render_report"))
    old = lambda p: json.load(open(p)) if only and os.path.exists(p) else {}
    durs, texts, report = old(dpath), old(tpath), old(rpath).get("lines", {})
    for item in lines:
        if only and item["id"] not in only: continue
        y, info = render(k, item["text"], voice, speed)
        sf.write(f"{a.outdir}/{item['id']}.wav", y, OUT_SR, subtype="PCM_16")
        durs[item["id"]] = round(len(y) / OUT_SR, 3); report[item["id"]] = info; texts[item["id"]] = item["text"]
        print(item["id"], durs[item["id"]], "s |", " ".join(info["pauses"]),
              "| TP", info["true_peak_db"], "|", "; ".join(info["pron_warnings"]) or "pron ok", flush=True)
    json.dump(dict(sorted(durs.items())), open(dpath, "w"), indent=1)
    json.dump(dict(sorted(texts.items())), open(tpath, "w"), indent=1, ensure_ascii=False)
    json.dump(dict(voice=voice, speed=speed, lines=report), open(rpath, "w"), indent=1, ensure_ascii=False)
    if any(i["pron_warnings"] for i in report.values()): sys.exit("pronunciation check failed")


if __name__ == "__main__":
    main()
