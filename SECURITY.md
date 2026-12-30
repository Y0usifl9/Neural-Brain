# Security & Privacy Policy

**Neural Brain** runs **100% locally** on your machine.

- **Zero network access:** The Python MCP server (`server/neural_mcp.py`) makes no outbound HTTP/WebSocket calls and collects no telemetry.
- **Read-only transcript access:** It reads local Antigravity conversation transcripts (`transcript.jsonl` / `transcript_full.jsonl`) to build the visualization graph and compute all-time local token counts, and never modifies them.
- **Strict iframe CSP:** The UI (`ui/neural_map.html`) is a single self-contained HTML file with no external CDNs, scripts, or fonts.
- **Reporting a vulnerability:** Please open a private security advisory or issue at https://github.com/Y0usifl9/Neural-Brain/issues. Do not include private transcripts or API keys in public reports.
