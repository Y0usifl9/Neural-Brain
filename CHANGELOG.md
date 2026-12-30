# Changelog

## 1.5.0
- **Galaxy View (`Galaxy`)**: View multiple recent conversations as orbiting 3D clusters linked by shared files and concepts; click any hub to jump in.
- **Activity Heatmap (`Heat`)**: Color and scale neurons by output tokens and step duration (`durationMs`).
- **Error / Bottleneck Filter (`Errors`)**: One-click highlight for failed tool calls, slow steps, and heavy reasoning turns.
- **Daily Token Usage Chart**: Minimal inline bar chart of daily token burn inside the All-Time Tokens card.
- **Timeline Bookmarks**: Colored milestone dots (Prompts, Subagents, Errors) with `‹` / `›` jump buttons.
- **Opt-in Sound (`Sound`)**: Subtle Web Audio pentatonic chimes (or 8-bit blips in Pixel Mode) on neuron flashes, muted by default.
- **Export Snapshot (`PNG` / `JSON`)**: Download a 3D PNG screenshot or raw graph JSON.
- **Custom Accent & Saved Preferences**: Pick any custom accent color and persist theme/pixel/names/heatmap/sound settings locally via `save_prefs` / `get_prefs`.
- **Zen / Screenshot Mode (`Zen`, `H` / `Esc`)**: Hide all UI chrome for clean screenshots and GIFs.

## 1.4.0
- Redesigned default neurons away from blurry glowing orbs into crisp sculpted geometric/biological shapes (dendrite somas, hex prompts, beveled tool chips, hollow diamond files, ring concepts, orbital subagents).
- Added retro **Pixel Mode** (`Pixel: On / Off`) with hand-crafted pixel sprites, stair-stepped Bresenham synapses, square flash rings, and CRT scanlines.
- Standardized plugin ID (`neural-brain`) and MCP server key (`neural_brain`).
- Added `assets/preview.svg`, favicon/Apple-touch-icon assets for Safari/Chrome, and stricter CI validation.

## 1.3.0
- Added **all-time local token counter** across every local Antigravity transcript (`In / Cache / Out`).
- Added interactive GitHub Pages landing website (`docs/index.html`) and glowing brain-with-neurons logo (`assets/logo.svg`).

## 1.2.0
- Upgraded neuron flashes so every arriving spark and live data update flashes the target neuron with a shockwave ring.
- Added 5 live themes: **Obsidian**, **Cyber**, **Solar**, **Arctic**, and **Daylight**.

## 1.1.0
- Added `Names: Off` by default, decluttered compact HUD with `⋯` menu, fixed sparse-step Timeline Replay, and added instant pulsing `Thinking…` neuron.

## 1.0.0
- Initial release.
