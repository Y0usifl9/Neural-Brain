# Gemini Neural Map (Neural Brain)

An interactive **3D synaptic neural visualizer** plugin for Google Antigravity. It turns Gemini's live reasoning stream, tool calls, subagents, touched files, concept connections, and all-time token usage into a clean, pulsing 3D graph right inside the side pane or full-page view.

🌐 **Website:** [https://y0usifl9.github.io/Neural-Brain/](https://y0usifl9.github.io/Neural-Brain/) *(enable GitHub Pages → Source: **GitHub Actions** in repo Settings)*

> **Note:** Internal neural-network weights and activations inside Google's cloud servers are not exposed. Gemini Neural Map visualizes Gemini's **observable** reasoning steps, tool calls, subagents, touched files, and concepts from Antigravity's local `transcript.jsonl` / `transcript_full.jsonl` logs.

## Features

- **Zero-dependency MCP App** — Pure Python 3 standard-library stdio server + single self-contained HTML/Canvas 3D renderer (no Node, no npm, no pip installs, no external CDNs).
- **Instant Prompt Activation** — Auto-follows your latest active conversation and lights up a pulsing `Thinking…` neuron the moment a prompt or tool result lands.
- **Signal-Absorption Flashes** — Every arriving synapse spark and live data update flashes the receiving neuron with a white-hot flare, scale pop, and double shockwave ring.
- **All-Time Token Counter** — Sums every `input`, `cache_read`, and `output` token across all local Antigravity transcripts (cached per file for fast live polling), shown in the top bar and detailed in the `⋯` menu.
- **5 Visual Themes** — Switch instantly from the `⋯` menu (or cycle with `◐`):
  - **Obsidian** (violet/cyan bioluminescent dark)
  - **Cyber** (emerald/lime matrix dark)
  - **Solar** (amber/coral molten dark)
  - **Arctic** (cyan/ice glacier dark)
  - **Daylight** (crisp light-lab theme)
- **Clean & Uncluttered** — Slim top bar, single dismissible Thinking bar, **`Names: Off` by default** (hover or click any neuron to reveal details), and a collapsible **`⋯`** controls menu.
- **Timeline Replay** — Smoothly replays actual conversation milestones with flashes and action-potential sparks.
- **Full Thinking Inspector** — Click any neuron to view untruncated thinking text, token footprint (`In / Cache / Out`), tool arguments/results, and clickable connected neighbors.
- **Built-in Demo Mode** — Runs immediately even with no local transcripts or when previewed standalone in a browser.

## Installation

### Option 1: Antigravity CLI
```bash
agy plugin install https://github.com/Y0usifl9/Neural-Brain
```

### Option 2: Manual Install
Clone or copy this repository into your global Antigravity plugins folder:

```bash
git clone https://github.com/Y0usifl9/Neural-Brain.git ~/.gemini/config/plugins/gemini-neural-map
```

> **macOS GUI note:** If Antigravity reports `python3: command not found`, replace `"command": "python3"` in `mcp_config.json` with your full path (find it via `which python3`, e.g. `/opt/homebrew/bin/python3` or `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3`).

## Usage

- **Side pane:** Click **"+"** in the Antigravity side pane and select **Neural Map**.
- **Full page:** Select **Neural Map** in the left sidebar.
- **In chat:** Ask Gemini to *"Open the 3D Gemini Neural Map for this conversation."*

### Controls

| Action | Control |
| --- | --- |
| Orbit 3D | Drag |
| Pan | Shift-drag or right-drag |
| Zoom | Scroll / pinch |
| Reset camera | Double-click background (or `⋯` → `Reset`) |
| Inspect neuron | Click neuron (or click bottom Thinking bar) |
| Toggle names | `Names: Off / On` button |
| Switch theme | `⋯` → Theme swatches (or `◐ Next Theme`) |
| Replay reasoning | `⋯` → `▶` Timeline button |

## Repository Structure

```text
Neural-Brain/
├── plugin.json                  # Antigravity plugin manifest
├── mcp_config.json              # Stdio MCP server config
├── assets/logo.svg              # Plugin icon
├── server/neural_mcp.py         # Zero-dependency Python 3 MCP server
├── ui/neural_map.html           # Self-contained 3D visualizer (MCP App)
├── docs/index.html              # GitHub Pages landing site
├── .github/workflows/
│   ├── validate.yml             # CI manifest + MCP smoke test
│   └── pages.yml                # Auto-deploys docs/ to GitHub Pages
├── SECURITY.md
├── LICENSE                      # MIT License
└── README.md
```

## Validation & Publishing to Antigravity Marketplace

Before submitting to the Antigravity Plugin Marketplace:

```bash
agy plugin validate --strict .
```

Then submit the repository through the Antigravity Marketplace intake portal at [antigravity.google](https://antigravity.google).

## License

MIT — see [LICENSE](./LICENSE).
