<div align="center">

<img src="assets/logo.svg" width="120" height="120" alt="Neural Brain logo" />

# Neural Brain

**Interactive 3D synaptic visualizer for Google Antigravity.**

Watch Gemini's thinking stream, tool calls, subagents, touched files, concept links, and all-time local token usage light up as a live 3D brain.

[![Live Website](https://img.shields.io/badge/Website-Live%20Demo-c084fc?style=flat-square)](https://y0usifl9.github.io/Neural-Brain/)
[![Version](https://img.shields.io/badge/Version-2.3.0-38bdf8?style=flat-square)](./CHANGELOG.md)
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

> **Transparency note:** Internal neural-network weights and activations inside Google's cloud servers are not exposed. **Neural Brain** visualizes Gemini's *observable* reasoning stream—thinking blocks, tool calls, subagents, touched files, shared concepts, and token counts—from Antigravity's local transcript logs. If local logs are absent or their layout changes, built-in **Demo Mode** keeps the visualizer usable.

## Features

- **Crisp & retro Pixel modes** — Sculpted biological/geometric neurons (dendrite somas, hex prompts, tool chips, diamond files, ring concepts, orbital subagents) plus a toggleable **`Pixel: On / Off`** 8-bit connectome mode with Bresenham lines, pixel sprites, and CRT scanlines.
- **Galaxy view** — View recent conversations as linked 3D clusters and click any hub to open it.
- **Heatmap & Bottleneck filter** — Color/scale neurons by output tokens and step duration (`Heat`), or isolate failed/slow steps (`Errors`).
- **All-time token tracker, estimated cost (`$`), daily & model charts** — Sums every `input`, `cache_read`, and `output` token across all local transcripts with editable $/1M rates, a 10-day bar chart, and a per-model breakdown.
- **Live `tok/min` burn speedometer & Backtrack/Loop detection (`Loops`)** — Highlights fast token burn, repeatedly edited files, retried errors, and top token-burning files.
- **Thinking Diff (`Compare Chats`) & Shareable Summary Card (`1200×630 PNG`)** — Compare any two conversations side-by-side or export a ready-to-share summary card.
- **Cache Hit % meter, Loop/Cost Alerts & MD Report Export** — Live `% hit` pill + `context / 1M` bar, configurable `$`/loop alerts, and PR-ready `.md` reports saved to `~/Downloads/`.
- **Cross-Chat Failure Digest, Open File in Side Pane & 2D Tree Layout** — Aggregate errors/loops/notes across chats, open touched files directly in Antigravity, toggle **3D ↔ 2D Tree** (`T`), **Follow Cam** (`F`), **Age-Fade** (`A`), and press **`?`** for shortcuts.
- **Expandable Subagent Trees, Path/Regex Filter (`!exclude`), & Pinned Notes** — Expand spawned subagent transcripts in 3D, filter by regex, and pin golden notes onto any neuron.
- **Export, sound, custom accent & Zen mode** — Download `PNG`/`JSON`, toggle opt-in Web Audio chimes/8-bit blips, pick any custom accent color with saved preferences, or press `H` / `Esc` for clean screenshot mode.
- **5 live visual themes** — **Obsidian**, **Cyber**, **Solar**, **Arctic**, and **Daylight**.

## Install

### Option 1 · Antigravity CLI

```bash
agy plugin install https://github.com/Y0usifl9/Neural-Brain
```

### Option 2 · Manual install

```bash
git clone https://github.com/Y0usifl9/Neural-Brain.git ~/.gemini/config/plugins/neural-brain
```

> **Python path tip:** If Antigravity cannot find `python3` (common on minimal macOS GUI `PATH`s or Windows where Python is named `python`), replace `"command": "python3"` in `mcp_config.json` with the full path from `which python3` (or `where python` on Windows).

## Usage

- **Side pane:** Click **"+"** in Antigravity's side pane and select **Neural Brain**.
- **Full page:** Open **Neural Brain** from the left sidebar.
- **In chat:** Ask Gemini to *"Open Neural Brain for this conversation."*

## Controls

| Action | Control |
| --- | --- |
| Orbit 3D | Drag |
| Pan | Shift-drag or right-drag |
| Zoom | Scroll / pinch |
| Reset camera | Double-click background (or `⋯` → `Reset`) |
| Inspect neuron | Click neuron (or click bottom thinking bar) |
| Hide / show names | `Names: Off / On` button |
| Switch theme | `⋯` → theme swatches (or `◐ Next Theme`) |
| Replay reasoning | `⋯` → `▶` timeline button |

## Themes

| Theme | Style |
| --- | --- |
| **Obsidian** | Deep space violet & cyan (default) |
| **Cyber** | Neon emerald & lime matrix |
| **Solar** | Warm amber, coral & gold |
| **Arctic** | Crisp icy cyan & glacier blue |
| **Daylight** | Clean light-lab theme |

## Project Structure

```text
Neural-Brain/
├── assets/
│   ├── logo.svg                  # Brain-with-neurons logo
│   └── preview.svg               # 3D UI preview banner
├── docs/
│   ├── index.html                # GitHub Pages landing site
│   └── .nojekyll                 # Bypass Jekyll processing
├── server/neural_mcp.py          # Zero-dependency Python 3 MCP server
├── ui/neural_map.html            # Self-contained 3D visualizer (MCP App)
├── .github/workflows/
│   ├── validate.yml              # CI: manifests, SVGs & MCP smoke test
│   └── pages.yml                 # Optional GitHub Pages Actions workflow
├── mcp_config.json               # Stdio MCP server config
├── plugin.json                   # Antigravity plugin manifest
├── CHANGELOG.md                  # Release history
├── SECURITY.md                   # Local-only privacy policy
├── LICENSE                       # MIT License
└── README.md
```

## Privacy & Security

Neural Brain reads your local Antigravity transcripts **strictly on your machine** with zero telemetry. The only outbound request is an optional, toggleable hourly version check against `plugin.json` on GitHub (and downloading the release archive if you click **Update Now**). See [SECURITY.md](./SECURITY.md) for details.

## License

MIT © 2026 [POLAN](./LICENSE)
