# Scene patterns

Everything lives in `src/template.html`: the scenes as stacked `<div class="clip scene">` layers, and one GSAP timeline at the bottom. `build.py` replaces the `@@...@@` placeholders.

## How a scene is wired

```html
<div id="s4" class="clip scene" data-start="@@s4@@" data-duration="@@s4_d@@" data-track-index="2"><div class="in">
  ...content, absolutely positioned on the 1920x1080 canvas...
</div></div>
```

```js
scene("s4", T.s4, T.s5);          // fade in at its start, fade out before the next scene
```

To add a scene: add it to `scenes` in `film.json`, add the `<div>` with the same id, and add a `scene(...)` call with the next scene's start as its end. The last scene passes `null` as its end so it holds to the last frame. The first scene passes `true` as the fourth argument so the film does not open on a fade from blank.

HyperFrames shows a `.clip` only between its `data-start` and `data-duration`. Give every element the timeline animates a unique id.

## Times

`T` holds every time in seconds: `T.s4` (scene start), `T.end`, `T.vo.v05` (when clip v05 starts speaking), `T.vd.v05` (its length). Place a beat where the voice mentions it:

```js
const ok = T.vo.v09 + T.vd.v09 * 0.36;   // 36% of the way through the line
```

Estimate the fraction from where the phrase sits in the sentence, then check it in a snapshot.

## Helpers

| Helper | Effect |
|---|---|
| `rise(sel, t, d, y)` | Fade in while moving up `y` px |
| `pop(sel, t)` | Fade in with a small overshoot; good for badges and cards |
| `show(sel, t)` / `hide(sel, t)` | Fade |
| `zin(sel, t)` | Enlarged capture arrives (slight scale and rise) |
| `ring(sel, x, y, w, h, t)` | Outline a region; coordinates in canvas pixels |
| `type(sel, text, t, d)` | Reveal text one character at a time over `d` seconds |
| `at([sels], t)` / `off([sels], t)` | Unhide / hide elements that start with class `hid` |
| `busy(sel, t, n)` | Blink, for a tool call that is running |

Entrances take about 0.4 to 0.6 s. Leave at least 1.5 s of hold after the last thing arrives in a scene so it can be read.

## Product screen scene

Layers, bottom to top:

1. `.win.gwin` window frame with a title pill and the pre-scaled screenshot (`.shot`, 1600x760).
2. `.dim` inside the window, faded in when the enlarged capture arrives.
3. `.zc` enlarged capture (a separate, tight, sharp image), with an accent outline.
4. `.tag` one label of at most about six words.
5. `.ring` outlines, used either on the full page (before dimming) or on the enlarged capture.

Sequence that reads well: page alone for about a second with a ring on where to look, then hide the ring, dim, bring in the enlarged capture and its label. To change page state inside a scene (before and after a click), stack a second `.shot.shot2` and fade it in.

### Coordinates

`prep_shots.py` prints `k`, the scale from screenshot pixels to window pixels. With the window at left 160, top 130 and a 48 px title bar:

```
canvas x = 160 + screenshot x * k
canvas y = 130 + 48 + (screenshot y - crop_top) * k
```

For a ring on an enlarged capture, measure in the capture image and scale by `(capture width on canvas) / (image width)`, then add the capture's left and top. Always confirm ring positions in a snapshot; being 30 px off looks careless.

## Terminal scene

The terminal is a styled box, 1100 px wide and scaled 1.5x, so 28 px text is about 10 px in a 480 px chat player. Every line is already in the page with class `hid`. There are two variants; pick by how the feature is really used.

### Agent transcript

The timeline types the prompt in the input box, then moves it into the transcript and unhides lines at fixed times:

```js
type("#prompt-text", PROMPT, T.s3 + 0.5, 1.4);                 // about 30 characters a second
off(["#prompt-text"], T.s3 + 2.1); at(["#g-user", "#tuser"], T.s3 + 2.1);
at(["#g-t1", "#t1"], T.s3 + 2.4); busy("#t1-dot", T.s3 + 2.4, 3);   // tool call starts
tl.set("#t1-dot", { color: "#22C55E" }, T.s3 + 3.2); at(["#r1"], T.s3 + 3.2);   // result
at(["#g-a1", "#a1"], T.s3 + 3.7);                                // the agent's reply
```

What makes it believable:

- Real tool or command names, real ids, and the real shape of the result, taken from a run you did. Collapse long output the way the real tool does (`… +16 lines`).
- Tool-call lines in the form `● server - tool_name (MCP)(arg: value)`, result lines indented under an elbow mark. Draw both marks with the starter's `.tdot` and `.elbow` spans; do not type them as characters, because the bundled fonts have no glyph for them and a fallback font differs between machines.
- A dot that blinks while the call runs and turns green when the result line appears.
- Two tool calls at most. Six seconds is enough; ten is a wall of text.
- `.l` lines hold 58 characters and `.s` lines 68. Count before you write; overflowing lines are clipped. Shorten real output with `…` instead of shrinking the type, and use `.s` only for collapsed result lines.
- Keep the prompt to one line. Give the reason in the narration, not in the prompt.

Change `--agent` and the title text to match the tool being shown, and keep it generic if you are not sure of the real look.

### Plain shell

For a command-line feature, replace the transcript and input box with a prompt line and output lines:

```html
<div class="l"><span class="ps">$ </span><span id="cmd-text"></span><span id="tcur"></span></div>
<div class="l warn hid" id="o1">Are you sure you want to pause jobs? [y/N]: y</div>
<div class="l out hid" id="o2">Action PAUSE completed … {… errors: []}</div>
```

```js
type("#cmd-text", CMD, T.s3 + 0.5, CMD.length / 30);
at(["#o1"], T.s3 + 2.4); at(["#o2"], T.s3 + 3.3);
ring("#s3r", x, y, w, h, T.s3 + 4.0);      // outline the part of the output that proves it worked
```

Show the command, any confirmation prompt, and the few output lines that prove the result. Take the text from a real run (SKILL.md step 4 covers running against a local stub). If the command is longer than 56 characters, break it with a trailing `\` as a person would.

## Other building blocks

- **Card with rows** (`.card`, `.trow`, `.trow.miss`): a literal picture of a list something joins. The same card can open the film (with a gap), carry the title (the gap being filled) and close it (complete), which ties the film together.
- **Chat thread**: use the chat tool's real colours and the real bot avatar captured from the product. If a real message for the film's example exists, use a screenshot of it; if not, typeset one that matches the real message's structure and say in the hand-off that it is typeset.
- **Progress rail**: a row of step pills across the top for films with a multi-step flow. Add it only when there are at least four steps, and start it after the title.
- **Background colour for whose turn it is**: fade a second background layer in while the other person (reviewer, approver) acts, and out again afterwards.

## Captions

`build.py` writes one caption clip per chunk on track 10, timed by character share within the narration clip. Style is `.cap span`. Do not place content in the bottom 150 px of the canvas; captions live there. Centre scene content in what remains.

## 3D shots

If a shot truly needs 3D, render it in Blender to an MP4 at 1920x1080, 30 fps, and place it as a full-frame `<video class="clip" muted playsinline>` on track 1 with `data-start` and `data-duration`. Keep it to the title or the end card, match the background colour to `--paper`, and make sure the object is recognisably the thing it stands for.
