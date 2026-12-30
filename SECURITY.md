# Security & Privacy Policy

**Neural Brain** keeps all of your conversation data **100% local**.

- **Read-only local transcripts:** It reads local Antigravity transcripts (`transcript.jsonl` / `transcript_full.jsonl`) strictly on your machine and never uploads them or collects telemetry.
- **Optional GitHub update check:** By default (toggleable via **`⋯ → Tools → Auto: On / Off`**), the server checks `https://raw.githubusercontent.com/Y0usifl9/Neural-Brain/main/plugin.json` once per hour for a newer version string—sending **zero user data**. Clicking **`Update Now`** downloads the official `main.zip` archive from GitHub, validates against path traversal, preserves any custom `mcp_config.json` Python path, and skips overwriting if `.git/` exists.
- **Strictly opt-in anonymous install counter (default OFF):** On first launch, users are politely asked once whether to count their install anonymously. Declining saves `"declined"` locally and sends nothing. Opting in sends **one single** zero-ID `+1` request (`https://visitor-badge.laobi.icu/badge?page_id=Y0usifl9.Neural-Brain.installs`) with a generic `neural-brain` User-Agent—no UUIDs, no OS/Python info, no usernames, and no transcript data. Toggleable anytime in **`⋯ → Tools`**.
- **Strict iframe CSP:** The UI (`ui/neural_map.html`) is a single self-contained HTML file with no external CDNs, scripts, or fonts.
- **Reporting a vulnerability:** Please open a private security advisory or issue at https://github.com/Y0usifl9/Neural-Brain/issues. Do not include private transcripts or API keys in public reports.
