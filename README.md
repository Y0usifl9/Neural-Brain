<div align="center">

<img src="assets/logo.svg" width="120" height="120" alt="Neural Brain logo" />

# Neural Brain

**Interactive 3D synaptic visualizer for Google Antigravity.**

Watch Gemini's live reasoning stream, tool calls, subagent trees, touched files, backtrack loops, cache efficiency, estimated cost, and all-time local token usage light up as a clean 3D brain—or retro 8-bit pixel connectome.

[![Live Website](https://img.shields.io/badge/Website-Live%20Demo-c084fc?style=flat-square)](https://y0usifl9.github.io/Neural-Brain/)
[![Version](https://img.shields.io/badge/Version-3.0.0-38bdf8?style=flat-square)](./CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-34d399?style=flat-square)](./server/neural_mcp.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-818cf8?style=flat-square)](./LICENSE)
[![Downloads](https://img.shields.io/github/downloads/Y0usifl9/Neural-Brain/total?style=flat-square&color=34d399)](https://github.com/Y0usifl9/Neural-Brain/releases)
[![Stars](https://img.shields.io/github/stars/Y0usifl9/Neural-Brain?style=flat-square&color=fbbf24)](https://github.com/Y0usifl9/Neural-Brain/stargazers)
[![Opt-in Installs](https://visitor-badge.laobi.icu/badge?page_id=Y0usifl9.Neural-Brain.installs&left_text=opt-in+installs&left_color=1e293b&right_color=34d399)](#)
[![Views](https://visitor-badge.laobi.icu/badge?page_id=Y0usifl9.Neural-Brain&left_text=views&left_color=1e293b&right_color=8b5cf6)](#)

[Website](https://y0usifl9.github.io/Neural-Brain/) · [Install](#install) · [Features](#features) · [Controls](#controls) · [Changelog](./CHANGELOG.md) · [Security](./SECURITY.md)

<br />

<img src="assets/preview.svg" width="100%" alt="Neural Brain 3D interface preview" />

</div>

---

> **Transparency note:** Internal neural-network weights and activations inside Google's cloud servers are not exposed. **Neural Brain** visualizes Gemini's *observable* reasoning stream—thinking blocks, tool calls, subagent trees, touched files, shared concepts, and token counts—from Antigravity's local transcript logs. If local logs are absent or their layout changes, built-in **Demo Mode** keeps the visualizer usable.

## Features

### Visual & 3D Engine
- **Crisp & Retro Pixel Modes** — Sculpted scientific shapes (dendrite somas for thoughts, hex prompts, beveled tool chips, hollow diamond files, ring concepts, orbital subagents) plus a toggleable **`Pixel: On / Off`** 8-bit connectome with Bresenham lines, pixel sprites, square flash rings, and CRT scanlines.
- **3D Orbit ↔ 2D Tree Layout (`T`)** — Switch smoothly between an interactive 3D connectome and a flat top-down layered DAG when debugging tangled tool chains.
- **Signal-Absorption Flashes & Cinematic Follow (`F`)** — Every arriving spark and incoming data update flashes the target neuron with a sharp rim flare and expanding shockwave ring. Follow mode glides the camera toward newly firing steps automatically.
- **6 Live Themes + Custom Accent** — Choose **Obsidian**, **Cyber**, **Solar**, **Arctic**, **New Year 2027** (auto-switches at midnight 2027 with festive sparkles!), or **Daylight** from the dropdown menu, or pick any custom accent color.
- **Galaxy View (`G`), Age-Fade (`A`), & Zen Mode (`H`)** — Orbit multiple recent chats linked by shared files/concepts, cool older steps with age-fade, or hide all HUD chrome for clean screenshots/GIFs.

### Debugging, Cost & Analytics
- **Always-Visible Timeline Scrubber & Focus Trail** — Scrub the chain of thought directly from the bottom dock with colored jump dots for Prompts, Subagents, Errors, and Pinned Notes (`‹` / `›` + `Space` replay).
- **Backtrack / Loop Detection (`L`) & Alerts** — Automatically flags repeatedly edited files and errored/retried tools with amber warning rings, `LOOP / RETRY` badges, and configurable toast/chime alerts.
- **All-Time Tokens, Estimated Cost (`$`), & Cache Hit %** — Sums every local `input`, `cache_read`, and `output` token across all transcripts with editable `$/1M` rates, a `context / 1M` meter, a live `tok/min` speedometer, a 10-day bar chart, per-model breakdown, and top attributed files.
- **Cross-Chat Failure Digest & Pinned Notes** — Browse errors, backtrack loops, and custom pinned notes across recent local chats in one searchable modal with click-to-jump.
- **Thinking Diff (`Compare Chats`)** — Compare any two conversations side-by-side for token deltas, errors/loops, duration, shared files, and thinking snippets.
- **Expandable Subagent Trees & Open File in Side Pane** — Expand spawned subagent transcripts right inside the 3D graph, and click **`Open in Side Pane ↗`** on any File hub to open it directly in Antigravity.

### Exports, Audio & Updates
- **Command Palette (`⌘K`) & Clean Mode (`C`)** — Jump instantly to any neuron, file, chat, theme, or export, and hide meta noise (`update_steps`, `update_focus`) by default.
- **Exports saved to `~/Downloads/`** — One-click **Standalone Replay `.html`**, **1200×630 Summary Card PNG**, **3D Snapshot PNG**, **Graph JSON**, and PR-ready **Markdown Session Report (`.md`)**.
- **Folder Hulls, Line Churn (`+lines/-lines`), & Daily `$` Budget Bar** — Groups files by parent directory, estimates edit churn per file, and tracks today's spend against a custom goal.
- **Layered Web Audio Synth** — Opt-in (muted by default) soft glass chimes, marimba taps, harmonic pings, and cozy 8-bit micro-arpeggios in Pixel Mode.
- **GitHub Auto-Updates** — Optional hourly version check against `plugin.json` (toggleable **`Auto: On / Off`**) with safe one-click **`Update Now`** that preserves customized `mcp_config.json` Python paths.
- **Strictly Opt-In Anonymous Install Count** — Default **OFF**; asks once on first launch and sends a single zero-ID `+1` ping only if you tap **Yes, count me**.

## Install

### Option 1 · Antigravity CLI

```bash
agy plugin install https://github.com/Y0usifl9/Neural-Brain
```

### Option 2 · Manual clone

```bash
git clone https://github.com/Y0usifl9/Neural-Brain.git ~/.gemini/config/plugins/neural-brain
```

### Windows 11 / `python3` not found fix
Windows 11 ships a Microsoft Store `python3` stub that blocks `mcp_config.json` even when Python is already installed. Run this once to point `mcp_config.json` at your real Python binary automatically:

```powershell
py -3 "$env:USERPROFILE\.gemini\config\plugins\neural-brain\server\neural_mcp.py" --fix-config
```

*(macOS/Linux GUI users with a minimal `PATH` can run `python3 ~/.gemini/config/plugins/neural-brain/server/neural_mcp.py --fix-config`.)*

### Using with `antigravity-cli` (Live Browser Mode)
Since `antigravity-cli` runs in a terminal without a GUI side pane, launch Neural Brain in your browser watching your live `antigravity-cli` transcripts:

```bash
python ~/.gemini/config/plugins/neural-brain/server/neural_mcp.py --web
```
*(Or `py -3 ... --web` on Windows 11. Opens `http://127.0.0.1:8765` locally.)*

## Usage

- **Side pane:** Click **"+"** in Antigravity's side pane and select **Neural Brain**.
- **Full page:** Open **Neural Brain** from the left sidebar.
- **In chat:** Ask Gemini to *"Open Neural Brain for this conversation."*

## Controls & Shortcuts

| Key / Action | Effect |
| --- | --- |
| Drag / Shift-drag / Scroll | Orbit 3D / Pan / Zoom |
| Click neuron / Double-click bg | Inspect neuron / Reset camera |
| `⌘K` / `Ctrl+K` | Open **Command Palette** |
| `C` | Toggle **Clean Mode** (hide meta steps) |
| `Space` | Play / pause Timeline Replay |
| `P` | Toggle **Pixel Mode** |
| `N` | Show / hide neuron names |
| `T` | Toggle **3D Orbit ↔ 2D Tree** layout |
| `F` | Toggle **Cinematic Follow** camera |
| `G` | Toggle **Multi-Chat Galaxy** view |
| `A` | Toggle **Age-Fade** coloring |
| `L` / `E` | Toggle **Loops** / **Errors** filter |
| `H` / `Esc` | Toggle / exit **Zen** screenshot mode |
| `R` / `?` | Reset camera / Open shortcuts modal |

## Themes

| Theme | Style |
| --- | --- |
| **Obsidian** | Deep space violet & cyan (default) |
| **Cyber** | Neon emerald & lime matrix |
| **Solar** | Warm amber, coral & gold |
| **Arctic** | Crisp icy cyan & glacier blue |
| **New Year 2027** | Champagne gold, midnight navy & festive confetti (auto-switches Jan 1, 2027) |
| **Daylight** | Clean light-lab theme |

## Project Structure

```text
Neural-Brain/
├── assets/
│   ├── logo.svg                  # Brain-with-neurons logo
│   └── preview.svg               # 3D UI preview banner
├── docs/
│   ├── index.html                # GitHub Pages landing site
│   ├── logo.svg / favicon.*      # Web & Apple touch icons
│   └── .nojekyll                 # Bypass Jekyll processing
├── server/neural_mcp.py          # Zero-dependency Python 3 MCP server
├── ui/neural_map.html            # Self-contained 3D visualizer (MCP App)
├── .github/workflows/
│   ├── validate.yml              # CI: manifests, SVGs & MCP smoke test
│   ├── pages.yml                 # Optional GitHub Pages Actions workflow
│   └── release.yml               # Auto-packages v* release archives
├── mcp_config.json               # Stdio MCP server config
├── plugin.json                   # Antigravity plugin manifest
├── CHANGELOG.md                  # Release history
├── SECURITY.md                   # Privacy & network disclosure
├── LICENSE                       # MIT License
└── README.md
```

## Privacy & Security

- All conversation transcripts stay **100% local and read-only**—zero prompts, tool outputs, or personal data ever leave your machine.
- Optional hourly GitHub version check against `plugin.json` (toggleable **`Auto: On / Off`**).
- Strictly opt-in (default **OFF**) zero-ID anonymous install counter asked once on first launch.

See [SECURITY.md](./SECURITY.md) for full details.

## License

MIT © 2026 [POLAN](./LICENSE)
