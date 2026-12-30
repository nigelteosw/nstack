# launch-video-generate

Generates a short narrated product or feature launch video (about 45–90 seconds, 1920x1080 MP4) from code:

- HTML/CSS scenes animated with one GSAP timeline and rendered frame-by-frame via **HyperFrames**
- Real product screenshots with sharp zoomed call-outs
- Typeset coding-agent or shell terminal scenes
- Local **Kokoro** text-to-speech narration with burned-in captions
- Music bed ducked under narration and loudness-normalized

## Prerequisites

- **Node.js 22.19+** (`npx hyperframes@0.10.41`)
- **`ffmpeg`** and **`ffprobe`** on `PATH`
- **`uv`** for running the Python helper scripts
- **Kokoro ONNX model files** (`kokoro-v1.0.onnx` and `voices-v1.0.bin`) in `~/.cache/kokoro-onnx` or `$KOKORO_DIR`

## Included Skill

- [`launch-video-generate`](./skills/launch-video-generate/SKILL.md)
