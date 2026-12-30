---
name: launch-video-generate
description: Generates a short narrated product or feature launch video (about 45 to 90 seconds, 1920x1080 MP4) from code - HTML scenes rendered with HyperFrames, real product screenshots with call-outs, a coding-agent style terminal scene, local text-to-speech narration with burned-in captions, and a music bed. Use this whenever the user asks for a launch video, feature announcement video, product explainer, promo or demo film, an animated walkthrough to post in Slack or with an announcement, or wants to turn a screen recording or announcement copy into a polished video - even if they only say "make a video for this feature".
---

# Launch video

Build a launch film as one HTML page that HyperFrames records frame by frame. Nothing is screen-recorded: every scene is HTML moved by one GSAP timeline, so a copy change is an edit and a re-render, and nothing shakes or blurs.

The starter in `assets/starter/` is a working five-scene film (problem, title, terminal, product screen, call to action). Copy it, then replace its content.

## What you need

- Node 22.19 or later (for `npx hyperframes@0.10.41`), `ffmpeg` and `ffprobe` on PATH, `uv` for the Python scripts. `uv` fetches the Python packages from PyPI; if that is blocked on your network, point `uv` at your internal package index first.
- Kokoro model files, about 340 MB together, in one folder. Set `KOKORO_DIR` to that folder; without it the script looks in `~/.cache/kokoro-onnx`. Look there and ask the user for an existing copy before downloading, and ask the user before downloading these or a music track.

  | File | Download | sha256 |
  | --- | --- | --- |
  | `kokoro-v1.0.onnx` | `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx` | `7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5` |
  | `voices-v1.0.bin` | `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin` | `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d` |
- A browser tool to capture the real product, when the film shows real screens.

Work in a folder outside the product's code repository unless the user says otherwise.

In the commands below, `<skill>` is the folder that holds this `SKILL.md` (your agent provides it as the skill's base directory when the skill loads) and `<project>` is the film's folder.

**Keep the film on this machine.** A film usually shows internal product screens. HyperFrames can upload: never run its `share`, `publish` or `cloud` commands, and turn its usage telemetry off once with `npx --yes hyperframes@0.10.41 telemetry disable`.

## The order of work

Each step has a reason; skipping one is how the first versions of this film went wrong.

Copy this list into your task list or first reply, and tick each step as it finishes:

```
Task progress:
- [ ] 1. Story: one sentence, one example, beat list agreed with the user
- [ ] 2. Project created from the starter
- [ ] 3. Script written into film.json
- [ ] 4. Real material captured and masked
- [ ] 5. Scenes built, every scene snapshotted
- [ ] 6. Narration recorded
- [ ] 7. Render checked: frames, stillness, streams
- [ ] 8. Music mixed and loudness confirmed
- [ ] 9. Outside review done, fixes applied
- [ ] 10. Delivered with a hand-off note
```

### 1. Settle the story before any pixels

Read the announcement copy, any demo recording, and the feature itself. Then write, and show the user:

- **One sentence** the viewer should be able to repeat after a muted watch.
- **One realistic example** carried through every scene (one table, one column, one number). Check with the user that the example is something a real person would do; a plausible-looking but wrong example undermines the whole film.
- **A beat list**, one row per scene: what is on screen, the narration line, rough seconds.

Shape that works for a feature launch, about 60 seconds:

1. The consequence the viewer feels (not the product, not a logo).
2. Why they could not fix it before.
3. Title: the feature name and one line.
4. How to do it (the terminal scene, the UI scene, or both).
5. Proof it worked, on a real screen.
6. The other person's side, if the feature has a handoff (reviewer, approver).
7. One instruction to end on.

If the user is undecided on tone or structure, offer two or three directions as short TL;DRs and let them pick. Do not build before they choose. If you are running unattended and cannot ask, choose, and record each choice in the hand-off so the user can overrule it.

### 2. Create the project

```bash
sh <skill>/scripts/new_film.sh <new project dir>
```

The project has `src/film.json` (script and scene lengths), `src/template.html` (scenes and timeline), `assets/` and `HANDOFF.md` (the hand-off note you fill in at the end). `python3 <skill>/scripts/build.py <project>` fills the template and writes `index.html`. Never edit `index.html` by hand; it is overwritten.

### 3. Write the script into `src/film.json`

- `lines`: one entry per narration clip. Each entry is a list of caption chunks; the chunks joined are what the voice says, and each chunk is shown as one caption while it is spoken. Keep chunks under about 45 characters so they fit on one line at 52 px, and at least four or five words so they stay up long enough to read; `build.py` lists any chunk that is on screen too briefly. Re-chunking the same words needs a rebuild, not a re-recording.
- `scenes`: `id`, `vo` (the clip it plays), `min` seconds, `lead` (silence before the voice). A scene grows to fit its narration, so the film length follows the script.
- Write narration as plain spoken English. Around 150 words fill a minute. Never spell acronyms with dots ("A.I.", "M.C.P."): each dot is read as a sentence end and the voice stops dead mid-phrase.
- Say only what is true of the product today. Check claims against the code or a real run, and prefer "can" and "optionally" over promises the product does not keep.

`build.py` estimates clip lengths from word counts until narration exists, so layout work can start straight away.

### 4. Capture real material

Real screens persuade; mock-ups read as fake. Read `references/capture.md` before capturing. In short:

- Do the feature for real on a test or staging environment and capture each step at full page width. Ask the user before any step that writes data or notifies people.
- Mask personal names and handles in the page before the screenshot.
- Capture each region you will enlarge as its own tight, sharp image. Do not enlarge a full-page screenshot.
- Scale page screenshots once with `<skill>/scripts/prep_shots.py`; it prints the factor for turning screenshot coordinates into canvas coordinates.
- For a command-line feature there may be no screens at all. Get the real output instead: run the real command somewhere harmless. If it would touch a real system, run it against a local stub that returns the real response shape (read the server code for it), with a throwaway home directory and config, and keep the captured output in the project as evidence.

### 5. Build the scenes in `src/template.html`

Read `references/scenes.md` for the scene patterns and helper functions. The rules that matter most:

- **One point of emphasis per moment.** Show the page for orientation, then dim it and show one enlarged capture with one label. A screenshot plus an inset plus two labels is unreadable at Slack size.
- **Type sizes are floors, not suggestions:** captions 52 px, call-out labels 38 px, any other text 28 px, terminal text 28 px in a box scaled 1.5x with lines of at most 58 characters. The film is watched inline in a chat window about 480 px wide, where 40 px captions become 10 px. Shorten terminal lines to fit; do not shrink the type.
- **Use the frame.** Centre each scene's content in the area above the captions (the top 930 px). A small card in the top half with empty space under it looks unfinished; make it bigger.
- **Scenes only fade.** No slow zoom or drift on a whole scene. Sub-pixel movement makes screenshots shimmer and viewers see the screen shaking.
- **Time beats to the narration** with `T.vo.<clip>` and `T.vd.<clip>` (start and length of each clip), not to fixed seconds, so re-recording a line does not break the sync.
- **The terminal scene is typeset, not recorded.** Run the real command or tool call first, then show the real tool names, ids and result shape, shortened. Never invent output. The starter has two variants: an agent transcript (prompt, tool calls, reply) and a plain shell (`$` command, output lines). Use the one that matches how people really use the feature.
- **Metaphors must explain themselves.** An abstract 3D object (tiles, blocks) was read as "a keyboard". Prefer a literal picture of the thing: the list the item joins, the table it protects. 3D is optional and this skill bundles no tooling for it; reach for Blender only for a shot that a labelled 2D card cannot do.
- Set `--accent` to the product's brand colour and use the product's real icon if the user supplies one.

Look at the result often; it takes seconds:

```bash
cd <project> && python3 <skill>/scripts/build.py . && npx --yes hyperframes@0.10.41 check && npx --yes hyperframes@0.10.41 snapshot --at "2.5,8,14" --no-end -o snaps
```

Then read `snaps/contact-sheet.jpg`. Pick one or two times inside every scene, after its animations have landed, and snapshot every scene again after any change to the page structure: a blank or half-empty scene shows up here and nowhere else.

`check` must report 0 errors, but 0 errors does not mean the film is right. Treat the warning `nested_clip_never_visible` as an error: a scene is not showing. `dead_stretch` means nothing on screen changed for about 3 seconds. That is normal for a deliberate hold such as a title card, but it is also what a blank scene looks like, so snapshot a time inside the stretch and confirm the scene is there. Then put `data-hold` on the element that is meant to sit still (the starter's title has it) and the warning goes away. Expected and harmless: contrast and overflow warnings on screenshots and the terminal, `nested_structure_needs_subcomposition`, `timeline_track_too_dense`, and `film_silent` until the narration is recorded. `build.py` refuses to build when `<div>` tags are unbalanced, a scene is nested inside another, or a scene in `film.json` has no block in the template; these are the usual causes of blank scenes. It also checks `film.json` and says in plain words what is wrong.

### 6. Record the narration

```bash
KOKORO_DIR=<models dir> uv run -q --python 3.12 --with kokoro-onnx==0.6.1 --with soundfile --with scipy --with pyloudnorm python <skill>/scripts/tts.py <project>/src/film.json <project>/assets/vo
```

It writes one WAV per clip at -18 LUFS, trims over-long pauses, softens clip endings, and writes `durations.json`. Rebuild afterwards so the scenes take the real lengths. `--only v03,v07` re-records single clips. After you change the words of a line, re-record that clip: until you do, `build.py` reports `NARRATION STALE`, leaves the clip silent and estimates its length. Changing only how a line is split into caption chunks needs no re-recording.

Product names are often mispronounced. Add a respelling in `film.json` (`"pronunciations": [["\\bAcmeDB\\b", "Ack-mee D B"]]`) and, if you know the target phonemes, a `pron_check` entry so a wrong reading fails the run.

You cannot hear audio. Say so to the user, and ask them to listen for unnatural stops and wrong names. If a speech-to-text tool is available, transcribe the clips as a check that every word is intelligible.

### 7. Render and check the render

```bash
cd <project> && npx --yes hyperframes@0.10.41 render -o renders/voice-only.mp4 --quiet
```

Check the file itself, not the preview:

- `ffprobe` for duration and that it has both a video and an audio stream.
- Pull frames from the MP4 at one moment per scene and look at them.
- **Stillness:** during a hold, consecutive frames must be identical. Run `uv run -q --python 3.12 --with pillow python -I <skill>/scripts/stillness.py renders/voice-only.mp4 <t1> <t2> ...` with a time in the middle of a hold in every scene. It prints `still` or `MOVING` per time; `MOVING` is fine only where an animation is playing. A single large difference among the ten frames is a video keyframe and is ignored.

### 8. Music

Only with a track the user chose or approved, under a licence that allows the intended use. Save the licence and source beside the track.

Places to find a track. Offer the user three to five candidates with links and let them listen and pick; you cannot hear them. Search for "product", "tech", "corporate" or "ambient", and prefer an instrumental at a moderate tempo that is at least as long as the film and ends on a clear final note.

| Source | Licence, in short | Watch for |
| --- | --- | --- |
| Pixabay Music, `https://pixabay.com/music/` | Free to use, no credit needed | Some tracks are registered with Content ID, which matters only if the film goes on YouTube |
| Mixkit, `https://mixkit.co/free-stock-music/` | Its own free stock music licence | Read that licence on the site before use |
| Incompetech, `https://incompetech.com/music/royalty-free/` | Free with a credit to the composer; a paid licence removes the credit | Put the credit in the hand-off note and wherever the film is posted |
| Free Music Archive, `https://freemusicarchive.org/` | Set per track, mostly Creative Commons | Skip tracks marked NC (no commercial use) or ND (no use with video) |
| YouTube Audio Library, in YouTube Studio | Written for videos published on YouTube; needs a sign-in | Use it only for a film that will be posted on YouTube |

Licences change and differ per track, so read the track's own page before use, and ask the user before downloading anything.

```bash
sh <skill>/scripts/music_profile.sh <track>          # prints the suggested END value
sh <skill>/scripts/mix_music.sh renders/voice-only.mp4 <track> renders/final.mp4 <END>
```

The track must be at least as long as the film; the script stops if it is not. The mix uses the stretch of the track that finishes at END, so the music's own final hit lands a second or two before the film ends and rings out on the end card. It lowers the bed whenever the voice speaks, then brings the whole mix to -16 LUFS (`TARGET_LUFS` to change) and limits the peaks. Confirm with `ffmpeg -i final.mp4 -af ebur128=peak=true -f null -`: about -16 LUFS and a peak under -0.5 dBFS.

### 9. Get an outside review, then cut

You built it, so you cannot see it fresh. `sh <skill>/scripts/review_pack.sh <project> <mp4>` writes timestamped frame sheets and the script to `review/`. Give those to a reviewer that has not seen the work (a subagent, or another model through its CLI) and ask for ranked problems: what a first-time viewer would not understand, what is too small, what contradicts itself, what to cut. Expect "shorter" and "bigger text"; both are usually right.

### 10. Deliver

Send the MP4 with its length and size (Slack plays files inline well under about 20 MB), and fill in `HANDOFF.md` in the project (`new_film.sh` put the template there). Report plainly:

- what you checked from the rendered file, and that you have not heard the audio;
- what is drawn or typeset versus captured;
- any claim that depends on something you could not verify (for example, that the feature is live in production);
- anything you changed on a test environment, and whether it should be removed.

Posting the video anywhere is the user's step unless they ask you to.

## Files in this skill

| Path | Use |
|---|---|
| `scripts/new_film.sh` | Copy the starter into a new project and build it |
| `scripts/build.py` | `film.json` + `template.html` to `index.html` |
| `scripts/tts.py` | Narration with Kokoro |
| `scripts/prep_shots.py` | Scale screenshots to the window size |
| `scripts/stillness.py` | Measure movement between consecutive frames |
| `scripts/music_profile.sh`, `scripts/mix_music.sh` | Choose the stretch of a track, mix it under the voice |
| `scripts/review_pack.sh` | Frame sheets and script for an outside reviewer |
| `references/scenes.md` | Scene patterns, helpers, coordinates, terminal details |
| `references/capture.md` | Capturing and masking real product screens |
| `assets/starter/` | The working starter film |
| `assets/HANDOFF.template.md` | The hand-off note; `new_film.sh` copies it into the project as `HANDOFF.md` |
