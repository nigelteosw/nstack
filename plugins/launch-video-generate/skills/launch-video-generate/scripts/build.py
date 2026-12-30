"""Fill src/template.html with scene timings, captions and narration -> index.html

usage: python3 build.py <film dir>

Reads <film>/src/film.json:
  "vo_dir": "assets/vo"                       narration WAVs + durations.json (from tts.py)
  "lines":  {"v01": ["caption chunk", ...]}   one entry per narration clip; chunks become captions (plain text, escaped)
  "scenes": [{"id": "s1", "vo": "v01", "min": 5.0, "lead": 0.4, "fixed": false}, ...]
A scene lasts max(min, lead + clip length + 0.5), or exactly min when "fixed" is true.
Until durations.json exists, clip length is estimated from the word count, so layout work can start before recording.

Placeholders replaced in template.html:
  @@<id>@@ scene start   @@<id>_d@@ scene length   @@DUR@@ film length
  @@TIMES@@ JSON of all times (T.<id>, T.end, T.vo.<clip> start, T.vd.<clip> length)
  @@CAPTIONS@@ caption clips   @@AUDIO@@ narration clips
"""
import html as htmllib, json, os, re, sys
root = os.path.abspath(sys.argv[1]); spec = json.load(open(f"{root}/src/film.json"))
vo_dir = spec.get("vo_dir", "assets/vo"); dpath = f"{root}/{vo_dir}/durations.json"
have_vo = os.path.exists(dpath)
dur = json.load(open(dpath)) if have_vo else {}
lines = {k: (v if isinstance(v, list) else [v]) for k, v in spec["lines"].items()}

# Plain messages for the mistakes that are easy to make in film.json.
errs, used = [], {}
for k, chunks in lines.items():
    if not "".join(chunks).strip(): errs.append(f'line "{k}" has no text')
for sc in spec["scenes"]:
    sid = sc.get("id", "?")
    if not isinstance(sc.get("min"), (int, float)): errs.append(f'scene "{sid}" needs a number for "min" (its shortest length in seconds)')
    v = sc.get("vo")
    if v and v not in lines: errs.append(f'scene "{sid}" uses narration "{v}", which is not in "lines"')
    if v and v in used: errs.append(f'narration "{v}" is used by both scene "{used[v]}" and scene "{sid}"; a clip plays once')
    if v: used[v] = sid
if errs: sys.exit("film.json: " + "; ".join(errs))

# Narration is usable only when the clip exists and texts.json (written by tts.py) shows it was recorded from the
# words now in film.json. Without that record a clip cannot be trusted, so it counts as stale. A stale or missing clip falls back to an estimated length and plays no audio, so layout work can go on.
tpath = f"{root}/{vo_dir}/texts.json"
texts = json.load(open(tpath)) if os.path.exists(tpath) else None
stale = []
for k, chunks in lines.items():
    ok = k in dur and os.path.exists(f"{root}/{vo_dir}/{k}.wav") and texts is not None and texts.get(k) == " ".join(chunks)
    if have_vo and k in used and not ok: stale.append(k)
    if not ok: dur[k] = round(len(" ".join(chunks).split()) / 2.6 + 0.4, 2)  # ~155 words a minute
T, t0, VO, overrun = {}, 0.0, [], []
for sc in spec["scenes"]:
    T[sc["id"]] = round(t0, 3); v = sc.get("vo"); lead = sc.get("lead", 0.4)
    if v: VO.append((v, t0 + lead))
    need = lead + dur[v] + 0.5 if v else 0
    if v and sc.get("fixed") and sc["min"] < need - 0.5: overrun.append(f'{sc["id"]} ({sc["min"]} s for {lead + dur[v]:.1f} s of narration)')
    t0 += sc["min"] if sc.get("fixed") else max(sc["min"], need)
T["end"] = round(t0, 3)
T["vo"] = {v: round(st, 3) for v, st in VO}; T["vd"] = {v: dur[v] for v, _ in VO}
caps, auds, n, short = [], [], 0, []
for vid, start in VO:
    chunks, d = lines[vid], dur[vid]; total = sum(len(c) for c in chunks); t = start
    if have_vo and vid not in stale:
        auds.append(f'  <audio id="a-{vid}" class="clip" data-start="{start:.3f}" data-duration="{d:.3f}" data-track-index="20" data-volume="1" src="{vo_dir}/{vid}.wav"></audio>')
    for i, c in enumerate(chunks):
        cd = d * len(c) / total + (0.25 if i == len(chunks) - 1 else 0); n += 1
        if cd < max(1.2, 0.2 * len(c.split())): short.append(f"{vid}: '{c}' {cd:.1f}s")
        caps.append(f'  <div id="cap{n}" class="clip cap" data-start="{t:.3f}" data-duration="{cd:.3f}" data-track-index="10"><span>{htmllib.escape(c)}</span></div>')
        t += d * len(c) / total
html = open(f"{root}/src/template.html").read()
ids = [s["id"] for s in spec["scenes"]] + ["end"]
for a, b in zip(ids, ids[1:]):
    html = html.replace(f"@@{a}_d@@", f"{T[b] - T[a]:.3f}")
for k in sorted(ids, key=len, reverse=True):
    html = html.replace(f"@@{k}@@", f"{T[k]:.3f}")
html = (html.replace("@@DUR@@", f"{T['end']:.3f}").replace("@@TIMES@@", json.dumps(T))
        .replace("@@CAPTIONS@@", "\n".join(caps)).replace("@@AUDIO@@", "\n".join(auds)))
# A missing </div> nests every later scene inside an earlier one; the film then goes blank after that scene
# and `hyperframes check` still reports 0 errors. Catch it here. Comments are skipped: they may hold example markup.
depth, bad = 0, []
for m in re.finditer(r"<div\b[^>]*>|</div>", re.sub(r"<!--.*?-->", "", html[:html.rindex("<script>")], flags=re.S)):
    tag = m.group(0)
    if tag == "</div>": depth -= 1; continue
    if 'class="clip scene"' in tag and depth != 1: bad.append(re.search(r'id="([^"]+)"', tag).group(1) + f" at depth {depth}")
    depth += 1
missing = [s["id"] for s in spec["scenes"] if not re.search(rf'<div\b[^>]*\bid="{re.escape(s["id"])}"[^>]*class="clip scene"', html)]
assert not missing, f"film.json has scenes with no <div id=... class=\"clip scene\"> in template.html (they would play as blank): {missing}"
assert not bad, f"scene divs must be direct children of #root; unbalanced <div> before: {bad}"
assert depth == 0, f"unbalanced <div> tags in template.html (depth {depth} at end)"
left = [l.strip()[:90] for l in html.splitlines() if "@@" in l]
assert not left, f"unfilled placeholders: {left[:3]}"
open(f"{root}/index.html", "w").write(html)
state = "NOT RECORDED YET (estimated timings)" if not have_vo else "on" if not stale else "STALE"
print(f"built {T['end']:.1f} s film, {len(caps)} captions, narration {state}")
if stale: print(f"NARRATION STALE: {', '.join(stale)} changed or were never recorded. They are silent and their timing is estimated."
                f" Re-record with tts.py --only {','.join(stale)} and build again.")
if overrun: print("fixed scenes shorter than their narration (the voice runs into the next scene):", "; ".join(overrun))
if short: print("captions on screen too briefly to read (merge with a neighbour chunk):", "; ".join(short))
print("scene starts:", {k: v for k, v in T.items() if isinstance(v, (int, float))})
