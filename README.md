<div align="center">

<img src="assets/logo.svg" width="128" height="128" alt="Neural Brain logo" />

# Neural Brain

**Interactive 3D synaptic visualizer for Google Antigravity.**

Watch Gemini's thinking stream, tool calls, subagents, touched files, concept links, and all-time token usage light up as a live 3D brain.

[![Live Website](https://img.shields.io/badge/Website-Live%20Demo-c084fc?style=flat-square)](https://y0usifl9.github.io/Neural-Brain/)
[![Version](https://img.shields.io/badge/Version-1.3.0-38bdf8?style=flat-square)](./plugin.json)
[![Python](https://img.shields.io/badge/Python-3.10%2B-34d399?style=flat-square)](./server/neural_mcp.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-818cf8?style=flat-square)](./LICENSE)

[Website](https://y0usifl9.github.io/Neural-Brain/) · [Install](#install) · [Features](#features) · [Controls](#controls) · [Security](./SECURITY.md)

</div>

---

> **Transparency note:** Internal neural-network weights and activations inside Google's cloud servers are not exposed. **Neural Brain** visualizes Gemini's *observable* reasoning stream—thinking blocks, tool calls, subagents, touched files, shared concepts, and token counts—from Antigravity's local transcript logs.

## Features

- **Zero-dependency MCP App** — Pure Python 3 stdlib stdio server + single self-contained HTML5 Canvas 3D renderer. No Node, no npm, no pip packages, and no external CDNs.
- **Instant prompt activation** — Auto-follows your latest active conversation and lights up a pulsing `Thinking…` neuron as soon as a prompt or tool result hits disk.
- **Signal-absorption flashes** — Every arriving synapse spark and live data update flashes the receiving neuron with a white-hot flare, scale pop, and double shockwave ring.
- **All-time token tracker** — Aggregates every `input`, `cache_read`, and `output` token across all local Antigravity transcripts (cached per file for fast polling), shown in the top bar and detailed inside `⋯`.
- **5 live visual themes** — **Obsidian**, **Cyber**, **Solar**, **Arctic**, and **Daylight** update both the glass HUD and the 3D palette in real time.
- **Decluttered & compact** — Slim top bar, collapsible `⋯` menu, dismissible thinking bar, and **`Names: Off` by default** (hover or click to reveal details).
- **Timeline replay** — Step through real conversation milestones with flashes and traveling action-potential sparks.
- **Full thinking inspector** — Click any neuron to read untruncated thinking text, token footprint (`In / Cache / Out`), tool arguments/results, and clickable connected neighbors.
- **Built-in Demo Mode** — Preview immediately even without local transcripts or standalone in a browser.

## Install

### Option 1 · Antigravity CLI

```bash
agy plugin install https://github.com/Y0usifl9/Neural-Brain
```

### Option 2 · Manual install

```bash
git clone https://github.com/Y0usifl9/Neural-Brain.git ~/.gemini/config/plugins/gemini-neural-map
```

> **macOS GUI tip:** If Antigravity cannot find `python3` in its GUI `PATH`, replace `"command": "python3"` in `mcp_config.json` with the full path from `which python3` (e.g. `/opt/homebrew/bin/python3` or `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3`).

## Usage

- **Side pane:** Click **"+"** in Antigravity's side pane and select **Neural Map**.
- **Full page:** Open **Neural Map** from the left sidebar.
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
├── assets/logo.svg               # Brain-with-neurons logo
├── docs/
│   ├── index.html                # GitHub Pages landing site
│   └── .nojekyll                 # Bypass Jekyll processing
├── server/neural_mcp.py          # Zero-dependency Python 3 MCP server
├── ui/neural_map.html            # Self-contained 3D visualizer (MCP App)
├── .github/workflows/
│   ├── validate.yml              # CI: JSON, syntax & MCP smoke test
│   └── pages.yml                 # Optional GitHub Pages Actions workflow
├── mcp_config.json               # Stdio MCP server config
├── plugin.json                   # Antigravity plugin manifest
├── SECURITY.md                   # Local-only privacy policy
├── LICENSE                       # MIT License
└── README.md
```

## Privacy & Security

Neural Brain runs **100% locally**—no outbound network calls, no telemetry, and read-only access to your local Antigravity transcripts. See [SECURITY.md](./SECURITY.md) for details.

## Validation

```bash
agy plugin validate --strict .
```

## License

MIT © 2026 [POLAN](./LICENSE)
