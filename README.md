# nstack

Personal skills and plugins repository, compatible with **OpenCode**, **Antigravity**, **Claude Code**, and any agent supporting the [Agent Skills](https://agentskills.io) standard.

## Plugins

| Plugin | Description |
| --- | --- |
| [`launch-video-generate`](./plugins/launch-video-generate) | Generate short narrated 1920x1080 product or feature launch videos from code using HyperFrames, local Kokoro TTS, burned-in captions, real screenshots, and a music bed. |

## Installation

### OpenCode

**Option 1 — Install via `skills` CLI (recommended):**

```bash
# Install into OpenCode (add -g to install globally)
npx skills add nigelteosw/nstack -a opencode

# Or install a specific skill
npx skills add nigelteosw/nstack -a opencode --skill launch-video-generate
```

**Option 2 — Reference a local clone in `~/.config/opencode/opencode.json`:**

```json
{
  "$schema": "https://opencode.ai/config.json",
  "skills": {
    "paths": [
      "~/Projects/nstack/nstack/plugins/launch-video-generate/skills"
    ]
  }
}
```

**Option 3 — Symlink into OpenCode's global skills directory:**

```bash
mkdir -p ~/.config/opencode/skills
ln -s ~/Projects/nstack/nstack/plugins/launch-video-generate/skills/launch-video-generate \
  ~/.config/opencode/skills/launch-video-generate
```

*(Opening this repository directly in OpenCode also auto-loads its skills via the root `opencode.json`.)*

### Antigravity

Clone the repository and register the `plugins/` folder in `~/.gemini/config/plugins.json`:

```json
{
  "entries": [
    {
      "path": "~/Projects/nstack/nstack/plugins"
    }
  ]
}
```

Or open this repository directly as a workspace — `.agents/plugins.json` automatically exposes all plugins under `plugins/`.

### Claude Code

Add this repository as a marketplace and install a plugin:

```text
/plugin marketplace add nigelteosw/nstack
/plugin install launch-video-generate@nstack
```

## Structure

```text
.
├── .agents/
│   └── plugins.json                         # Antigravity plugin registry
├── .claude-plugin/
│   └── marketplace.json                     # Claude Code & skills CLI catalog
├── opencode.json                            # OpenCode workspace skill paths
└── plugins/
    └── <plugin-name>/
        ├── plugin.json                      # Antigravity plugin manifest
        ├── .claude-plugin/
        │   └── plugin.json                  # Claude Code plugin manifest
        ├── README.md
        └── skills/
            └── <skill-name>/
                └── SKILL.md
```

## Adding a New Plugin

1. Create `plugins/<plugin-name>/` with both `plugin.json` (Antigravity) and `.claude-plugin/plugin.json` (Claude Code).
2. Add your skills under `plugins/<plugin-name>/skills/<skill-name>/SKILL.md` (and optional `rules/`, `hooks.json`, or `mcp_config.json`).
3. Register the plugin entry in `.claude-plugin/marketplace.json`.
4. Add `plugins/<plugin-name>/skills` to `skills.paths` in `opencode.json`.
5. Add it to the table in this `README.md`.
