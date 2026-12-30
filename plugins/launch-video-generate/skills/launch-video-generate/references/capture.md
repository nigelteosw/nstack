# Capturing real product screens

## Before capturing

- Use a test or staging environment. Ask the user before any step that creates, submits, approves or deletes something, and say who will be notified. Record what you changed so it can be removed afterwards.
- Run the film's own example end to end (the same table, the same reason text), so every screen agrees with the narration. A screen that shows a different record from the one the film has been following is the first thing a reviewer notices.
- Enter the film's wording where the product lets you (the reason, the title), so the real screen carries the story.

## Taking the screenshots

- Use the user's signed-in browser when they offer it. Set a wide window (about 1680 px or more) so the page is in its desktop layout.
- Capture one full-page screenshot per step, at the moment the step's result is visible (the toast, the new row, the status badge). Toasts disappear in a few seconds: take the screenshot in the same batch as the click.
- For every region the film will enlarge (a row, a dialog, a result panel), take a separate tight capture with the browser's zoom or region screenshot so it is sharp at its final size. Enlarging a crop of the full page gives soft text.
- Capture dialogs without submitting when the action is not one the user approved; open, screenshot, cancel.

## Masking

Mask in the page, before the screenshot, so the result still looks like the product:

```js
// replace text in every text node; run again after the page re-renders
const map = { "real.name": "table.owner", "another.person": "owner.team" };
const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
for (let n; (n = w.nextNode()); ) { let t = n.nodeValue; for (const k in map) t = t.split(k).join(map[k]); if (t !== n.nodeValue) n.nodeValue = t; }
```

Mask personal names, handles and email addresses, other teams' channel and table names, and any real business figures. Replace the signed-in user with "you". Check the screenshot afterwards: avatars, tooltips and breadcrumbs are easy to miss.

## Using a screen recording as the source

If the only material is someone's screen recording, extract stills (`ffmpeg -ss <t> -i rec.mp4 -frames:v 1 out.png`) and treat them as screenshots. Expect lower sharpness, a cursor in the frame, and other people's names. Upscale small crops once with Lanczos and a light sharpen; do not play the recording itself inside a scene, because zooming into moving 1080p footage is soft and jittery.

## Preparing the images

```bash
uv run -q --python 3.12 --with pillow python -I <skill>/scripts/prep_shots.py <project>/assets/shots page1.jpg page2.jpg:88
```

`name:88` crops 88 rows off the top first (for example to drop a banner). Use the printed `k` for ring coordinates (see `scenes.md`).

## Things to note for the hand-off

- Any bug you saw in the product while capturing (wrong heading, empty field). They end up on screen; tell the user so the owner can fix them.
- Which screens are real captures and which are typeset.
- What you created or changed on the test environment.
