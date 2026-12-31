# Changelog

## 3.0.1
- **Responsive window resizing**: Added `ResizeObserver` for instant split-pane canvas updates, multi-step narrow/short breakpoints (down to `200px`), bottom-sheet Inspector on narrow panes (`≤ 760px`), auto-centering camera offset when the Inspector opens, and fluid popover/modal widths.

## 3.0.0
- **Cleaner, calmer minimal UI**: Streamlined top bar (`Pixel · Names · ⌘K · ⋯`), hides `cache` pill unless actively running, and turns **Clean Mode (`C`)** on by default to filter out meta noise (`update_steps`, `update_focus`).
- **Command Palette (`Cmd/Ctrl + K`)**: Jump instantly to any neuron, file, conversation, theme, export, or action.
- **Standalone Shareable Replay HTML (`⋯ → Tools → ▷ Replay HTML`)**: Exports a single self-contained `.html` 3D brain replay anyone can open in any browser without installing Antigravity.
- **Thinking Keyword Pulses**: Incoming thought nodes trace and flash existing File/Concept neurons mentioned in their reasoning text.
- **File-Diff Line Churn (`+lines / -lines`)**: Tracks approximate additions/deletions per file across `edit_file` and `write_file` calls.
- **Folder Grouping Hulls (`Folders`)**: Subtle dashed hulls group files sharing a parent directory.
- **Daily `$` Budget Goal Bar**: Editable daily spend goal inside **`⋯ → Stats`** with emerald→amber→rose progress indicator.
- **Idle "Sleep" Dim**: Gently calms dormant nodes when no run is active so live wake-ups pop immediately.

## 2.5.1
- **Truthful activity flashes**: Removed idle ambient sparks when a conversation isn't running—axon flashes now fire strictly along active thinking/tool-call pathways (scaled by real thought token output), on hover inspection, and during timeline replay.

## 2.5.0
- **Festive New Year 2027 theme (`New Year 2027`)**: Champagne gold, midnight navy, ruby/emerald accents, and gentle drifting sparkle confetti in both Crisp and Pixel modes.
- **Automatic midnight 2027 switch**: Automatically switches once when your local clock enters New Year's week (`Jan 1–7, 2027`), celebrates with a flash burst + toast, and remembers if you manually switch back.
- **New Release Notifications**: Checks GitHub Releases (`releases/latest`) alongside `plugin.json`, notifies once per new release with a toast, chime, optional native notification, top-bar `↑ vX.Y.Z` pill, release-notes snippet, and a **`Release ↗`** link.

## 2.4.0
- **Windows 11 & macOS `--fix-config` helper**: Run `py -3 .../server/neural_mcp.py --fix-config` (Windows) or `python3 .../server/neural_mcp.py --fix-config` (macOS/Linux) to automatically write your real Python executable into `mcp_config.json`—fixing the Windows 11 Microsoft Store `python3` alias error.
- **Standalone `--web` Browser Mode for `antigravity-cli`**: Run `python .../server/neural_mcp.py --web` to launch the full live 3D viewer on `http://127.0.0.1:8765` watching `antigravity-cli` transcripts in any browser.
- **Windows drive-letter file path support**: Improved file extraction and full-path tracking for Windows (`C:\...`) transcripts.

## 2.3.0
- **Cache Hit % & Context Meter**: Live `% hit` pill in the top bar plus a `context / 1M` progress bar inside **`⋯ → Stats`**.
- **Click-to-Open File in Antigravity**: File hub Inspector now includes **`Open in Side Pane ↗`** using `com.google.antigravity/toggle-aux-pane`.
- **Loop & Cost Alerts (`Alerts`)**: Opt-out toast + soft alert chime when a new backtrack loop fires or estimated session cost crosses your configurable `$` threshold.
- **Cross-Chat Failure & Notes Digest (`⚑ Digest`)**: New `get_failure_digest` MCP tool aggregates errors, loops, and pinned notes across recent local chats with click-to-jump.
- **Markdown Session Report (`📝 MD Report`)**: Saves a clean PR-ready `.md` summary straight to `~/Downloads/` via `save_export`.
- **3D ↔ 2D Tree Layout (`2D Tree` / `T`)**, **Cinematic Follow Camera (`Follow` / `F`)**, **Age-Fade Coloring (`Age` / `A`)**, and **Keyboard Shortcuts Modal (`?`)**.

## 2.2.0
- **Strictly opt-in, zero-ID anonymous install counter (default OFF)**: First-time users get a polite non-blocking prompt (`No thanks` / `Yes, count me`). Opting in sends a single zero-ID `+1` ping once; declining sends nothing. Toggleable anytime inside **`⋯ → Tools`**.
- Added **`opt-in installs`** badge to `README.md` and transparent disclosure in `SECURITY.md`.

## 2.1.1
- **Fixed GitHub auto-update SSL error on macOS**: Uses `certifi` / `/etc/ssl/cert.pem` strictly verified TLS contexts with automatic `curl` fallback (no insecure SSL bypass).
- **Fixed `Summary Card`, `3D Snapshot`, and `Graph JSON` inside Antigravity**: Sandboxed iframes block `<a download>` — added `save_export` MCP tool to save PNG/JSON exports straight to `~/Downloads/` with a confirmation toast.
- **Theme dropdown menu**: Replaced the horizontal row of theme buttons with a clean dropdown inside **`⋯ → View`**.
- **Richer Web Audio sound engine**: Layered glass-chime chords, marimba tool taps, high harmonic pings, and cozy 2-step 8-bit micro-arpeggios in Pixel Mode—filtered cleanly through a master low-pass.

## 2.1.0
- **Auto-update check from GitHub (`check_update` / `apply_update`)**: Checks `plugin.json` on `Y0usifl9/Neural-Brain` once per hour (zero user data sent, toggleable via **`Auto: On / Off`** in `⋯ → Tools`).
- **One-click `Update Now`**: Safely downloads and installs the latest GitHub archive without requiring `git`, rejects path-traversal zip entries, preserves customized `mcp_config.json` Python paths, and refuses to overwrite Git dev clones.
- Updated `SECURITY.md` and docs to transparently document the optional GitHub update check.

## 2.0.0
- **Prettier Tabbed UI (`View` · `Stats` · `Tools`)**: Elevated glassmorphism with subtle inner sheen, clean scrollbars, top-bar pill dividers, and organized tabs so the 3D view stays uncluttered.
- **Estimated Cost Counter (`~$`)**: Approximate all-time and session cost with editable $/1M `In / Cache / Out` rates persisted locally.
- **Model Breakdown Chart**: Segmented bar + legend showing which models burned what share of your all-time tokens.
- **Live Token Burn Rate (`tok/min`)**: Dynamic emerald/amber/crimson pill in the top bar that spikes when loops burn tokens fast.
- **Thinking Diff / Side-by-Side Compare**: Compare any two conversations (`compare_conversations`) for token deltas, errors/loops, shared files, and thinking snippets.
- **Shareable Summary Card (`Card PNG`)**: Generates a 1200×630 social-ready card combining the live 3D brain and session stats.
- **Path / Regex Graph Filter**: Filter or `!exclude` nodes with live regex validation.
- **Expandable Subagent Trees**: Automatically detects spawned subagent transcripts and expands/collapses their child steps inside the 3D brain.
- **Pinned Step Notes**: Pin custom notes (e.g. *"hallucinated API here"*) onto any neuron—saved locally, marked with golden pins in 3D and on the Timeline Scrubber.

## 1.6.0
- **Always-visible Timeline Scrubber & Focus Trail**: Moved the chain-of-thought slider (with colored bookmark dots and `‹` `▶` `›`) out of `⋯` into an ultra-slim bottom dock. Scrubbing backward spotlights the active step and immediate prior step so you can see exactly which nodes fired right before any mistake.
- **Backtrack / Loop Detection (`Loops`)**: Automatically flags files edited/read repeatedly and errored/retried tools with a dashed amber warning ring, `LOOP / RETRY` badge, and one-click `Loops` filter.
- **Per-File Token Burn**: Attributes turn `input + output` tokens across touched files and renders a compact **Top Attributed Files** bar chart inside `⋯` (plus exact counts in the file Inspector).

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
