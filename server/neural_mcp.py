#!/usr/bin/env python3
"""Zero-dependency MCP stdio server for the Neural Brain 3D visualizer.

Reads local Antigravity conversation transcripts (transcript.jsonl / transcript_full.jsonl)
and transforms Gemini's reasoning stream, tool calls, subagents, touched files, and
concepts into a 3D neural/synaptic graph served as an MCP App.
"""

from __future__ import annotations

import argparse
import base64
import collections
import glob
import http.server
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_URI = "ui://neural-brain/app.html"
APP_MIME = "text/html;profile=mcp-app"
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HTML = PLUGIN_ROOT / "ui" / "neural_map.html"
REPO_URL = "https://github.com/Y0usifl9/Neural-Brain"
REMOTE_MANIFEST_URL = "https://raw.githubusercontent.com/Y0usifl9/Neural-Brain/main/plugin.json"
REMOTE_RELEASE_API_URL = "https://api.github.com/repos/Y0usifl9/Neural-Brain/releases/latest"
REMOTE_ARCHIVE_URL = "https://github.com/Y0usifl9/Neural-Brain/archive/refs/heads/main.zip"
OPT_IN_INSTALL_PING_URL = "https://visitor-badge.laobi.icu/badge?page_id=Y0usifl9.Neural-Brain.installs"
_UPDATE_CACHE: dict[str, Any] = {"ts": 0.0, "result": None}

BRAIN_ROOTS = [
    os.path.expanduser("~/.gemini/antigravity/brain"),
    os.path.expanduser("~/.gemini/antigravity-ide/brain"),
    os.path.expanduser("~/.gemini/antigravity-cli/brain"),
]

UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE)

# In-memory parse cache: path -> (mtime, size, graph_dict)
_GRAPH_CACHE: dict[str, tuple[float, int, dict[str, Any]]] = {}
# Per-transcript full token cache: path -> (mtime, size, (in_tok, cache_tok, out_tok, by_day, by_model))
_TOKEN_CACHE: dict[str, tuple[float, int, tuple[int, int, int, dict[str, list[int]], dict[str, list[int]]]]] = {}

_DATA_DIR = os.environ.get("PLUGIN_DATA") or os.path.join(os.path.expanduser("~"), ".config", "neural-brain")
_PREFS_PATH = ""


def _prefs_file() -> str:
    return _PREFS_PATH or os.path.join(_DATA_DIR, "prefs.json")


def load_prefs() -> dict[str, Any]:
    try:
        with open(_prefs_file(), "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_prefs(prefs: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "theme", "customAccent", "pixelMode", "showLabels", "heatmap",
        "soundOn", "autoOrbit", "showTicker", "costRates", "notes", "autoUpdateCheck",
        "installTelemetryChoice", "installPingSent", "alertsOn", "alertCostUsd",
        "newYear2027Switched", "lastNotifiedVersion", "budgetUsd", "cleanMode", "showFolders",
    }
    clean = {k: prefs[k] for k in allowed if k in prefs}
    path = _prefs_file()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        current = load_prefs()
        current.update(clean)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2)
        return {"ok": True, "prefs": current}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "prefs": clean}

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "into", "will", "should",
    "would", "could", "have", "has", "had", "been", "being", "were", "was", "are",
    "not", "but", "what", "when", "where", "which", "while", "how", "why", "who",
    "also", "just", "like", "then", "than", "more", "most", "some", "such", "only",
    "very", "much", "make", "made", "need", "needs", "want", "wants", "using", "used",
    "use", "user", "request", "initial", "step", "steps", "next", "first", "last",
    "here", "there", "their", "them", "they", "your", "ours", "about", "after",
    "before", "between", "through", "over", "under", "again", "both", "each", "many",
    "check", "read", "write", "file", "files", "code", "tool", "tools", "call",
    "calls", "path", "true", "false", "null", "none", "json", "text", "data",
    "done", "info", "line", "lines", "list", "view", "open", "create", "update",
    "build", "looks", "look", "seems", "good", "well", "great", "now", "let",
    "lets", "keep", "work", "working", "run", "running", "start", "started",
    "system", "model", "agent", "output", "input", "result", "results",
}

FILE_EXT_RE = re.compile(
    r"(?:~|/|[A-Za-z]:\\|[A-Za-z0-9_.-]+[/\\])+[A-Za-z0-9_.-]+\.(?:py|js|mjs|cjs|ts|tsx|jsx|json|jsonc|jsonl|md|html|css|svg|yaml|yml|toml|dart|go|rs|sh|zsh|bat|cmd|ps1|txt|sql|env|cfg|ini|xml)\b"
)
BARE_FILE_RE = re.compile(
    r"\b([A-Za-z0-9_-]{2,40}\.(?:py|js|ts|tsx|jsx|json|md|html|css|svg|yaml|yml|dart|go|rs|sh|jsonl))\b"
)
BACKTICK_RE = re.compile(r"`([A-Za-z][A-Za-z0-9_./:-]{2,32})`")
TAG_STRIP_RE = re.compile(r"</?(?:USER_REQUEST|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|SYSTEM_MESSAGE)>")


def _log(msg: str) -> None:
    sys.stderr.write(f"[neural-brain] {msg}\n")
    sys.stderr.flush()


def _parse_iso(ts: str | None) -> float:
    if not ts:
        return 0.0
    try:
        if ts.endswith("Z"):
            ts = ts[:-1] + "+00:00"
        return datetime.fromisoformat(ts).timestamp()
    except Exception:
        return 0.0


def _humanize_model(model: str | None) -> str:
    if not model:
        return "Gemini"
    parts = [p for p in model.replace("_", "-").split("-") if p]
    if not parts:
        return model
    return " ".join(p.capitalize() for p in parts)


def _clean_user_prompt(raw: str) -> str:
    if not raw:
        return "User prompt"
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, re.DOTALL)
    text = m.group(1) if m else TAG_STRIP_RE.sub("", raw)
    text = re.sub(r"\s+", " ", text).strip()
    return text or "User prompt"


def _truncate(text: str, limit: int = 240) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _tool_category(name: str) -> str:
    n = (name or "").lower()
    if any(k in n for k in ("read", "list", "grep", "find", "glob", "view", "inspect")):
        return "read"
    if any(k in n for k in ("edit", "write", "create", "patch", "replace", "delete", "rm")):
        return "write"
    if any(k in n for k in ("command", "shell", "exec", "bash", "terminal", "task")):
        return "exec"
    if any(k in n for k in ("search", "web", "fetch", "browser", "curl", "http")):
        return "search"
    if any(k in n for k in ("subagent", "swarm", "message", "agent", "workflow")):
        return "agent"
    if any(k in n for k in ("update_steps", "update_focus", "ask_question", "schedule")):
        return "meta"
    return "tool"


def _tool_short_label(name: str, args: dict[str, Any] | None) -> str:
    args = args or {}
    if name in ("read_file", "write_file", "edit_file"):
        p = str(args.get("Path", "")).strip('"')
        if p:
            return f"{name.split('_')[0]}: {os.path.basename(p)}"
    if name == "run_command":
        summary = str(args.get("toolSummary", "")).strip('"')
        if summary:
            return _truncate(summary, 28)
        cmd = str(args.get("CommandLine", "")).strip('"')
        if cmd:
            return _truncate(cmd.split()[0], 22)
    if name == "search_web":
        q = str(args.get("query", "")).strip('"')
        if q:
            return f"search: {_truncate(q, 20)}"
    if name == "invoke_subagent":
        role = str(args.get("Role", "")).strip('"')
        if role:
            return f"agent: {_truncate(role, 20)}"
    return name


def _extract_file_refs(text: str) -> list[str]:
    if not text:
        return []
    found: list[str] = []
    seen: set[str] = set()
    for m in FILE_EXT_RE.finditer(text):
        p = m.group(0).strip('"\',;:()[]')
        base = os.path.basename(p)
        if not base or len(base) > 48:
            continue
        # Normalize to last 2 segments for compact uniqueness if generic name
        parts = [seg for seg in p.replace("\\", "/").split("/") if seg and seg not in (".", "..")]
        key = base.lower()
        if base.lower() in ("skill.md", "readme.md", "index.js", "index.ts", "plugin.json", "main.py"):
            label = "/".join(parts[-2:]) if len(parts) >= 2 else base
            key = label.lower()
        else:
            label = base
        if key not in seen:
            seen.add(key)
            found.append(label)
    if not found:
        for m in BARE_FILE_RE.finditer(text):
            base = m.group(1)
            key = base.lower()
            if key not in seen:
                seen.add(key)
                found.append(base)
    return found[:6]


def _extract_concepts(text: str) -> list[str]:
    if not text:
        return []
    found: list[str] = []
    seen: set[str] = set()
    # Prefer backticked identifiers/concepts first
    for m in BACKTICK_RE.finditer(text):
        tok = m.group(1).strip("._-:/")
        low = tok.lower()
        if len(tok) < 3 or low in STOPWORDS or "/" in tok or tok.endswith((".py", ".js", ".json", ".md", ".html")):
            continue
        if low not in seen:
            seen.add(low)
            found.append(tok)
    # Extract capitalized technical terms / phrases / words
    for m in re.finditer(r"\b([A-Za-z][A-Za-z0-9_-]{3,24})\b", text):
        tok = m.group(1)
        low = tok.lower()
        if low in STOPWORDS or low.isdigit():
            continue
        if "." in tok:
            continue
        # Favor camelCase, snake_case, kebab-case, acronyms, or domain terms
        if (
            "_" in tok
            or "-" in tok
            or (any(c.isupper() for c in tok[1:]) and any(c.islower() for c in tok))
            or (tok.isupper() and len(tok) <= 8)
            or low in (
                "mcp", "plugin", "webgl", "canvas", "three", "graphify", "neurons",
                "neuron", "synapse", "neural", "thinking", "transcript", "iframe",
                "sandbox", "protocol", "python", "server", "visualizer", "camera",
                "physics", "force", "shader", "bloom", "cluster", "subagent", "hooks",
                "gemini", "antigravity", "json", "rpc", "csp", "theme", "timeline",
                "animation", "context", "tokens", "memory", "architecture", "database",
                "auth", "api", "endpoint", "layout", "render", "browser", "flutter",
            )
        ):
            if low not in seen:
                seen.add(low)
                found.append(tok)
    return found[:8]


def _parse_json_line(line: str) -> dict[str, Any] | None:
    line = line.strip()
    if not line:
        return None
    try:
        obj = json.loads(line)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def _get_brain_roots(extra_roots: list[str] | None = None) -> list[str]:
    roots: list[str] = []
    if extra_roots:
        roots.extend(extra_roots)
    env_root = os.environ.get("ANTIGRAVITY_BRAIN_DIR")
    if env_root:
        roots.append(os.path.expanduser(env_root))
    roots.extend(BRAIN_ROOTS)
    out: list[str] = []
    seen: set[str] = set()
    for r in roots:
        if r and r not in seen and os.path.isdir(r):
            seen.add(r)
            out.append(r)
    return out


def _read_title_fast(path: str) -> tuple[str, bool]:
    title = ""
    is_running = False
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                if i > 12:
                    break
                obj = _parse_json_line(line)
                if not obj:
                    continue
                if obj.get("type") == "USER_INPUT":
                    title = _truncate(_clean_user_prompt(str(obj.get("content", ""))), 56)
                    break
        # Check tail for RUNNING status
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            if size > 8192:
                f.seek(size - 8192)
            tail = f.read().decode("utf-8", errors="replace").splitlines()
        for line in reversed(tail[-5:]):
            obj = _parse_json_line(line)
            if obj:
                is_running = obj.get("status") == "RUNNING"
                break
    except Exception:
        pass
    return title or "Conversation", is_running


def list_conversations(extra_roots: list[str] | None = None, limit: int = 24) -> list[dict[str, Any]]:
    items: list[tuple[float, dict[str, Any]]] = []
    now = time.time()
    seen_ids: set[str] = set()

    for root in _get_brain_roots(extra_roots):
        pattern = os.path.join(root, "*", ".system_generated", "logs", "transcript.jsonl")
        for path in glob.glob(pattern):
            try:
                st = os.stat(path)
            except OSError:
                continue
            conv_id = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(path))))
            if conv_id in seen_ids:
                continue
            seen_ids.add(conv_id)
            title, running = _read_title_fast(path)
            age = max(0.0, now - st.st_mtime)
            items.append((
                st.st_mtime,
                {
                    "id": conv_id,
                    "title": title,
                    "mtime": st.st_mtime,
                    "ageSeconds": round(age, 1),
                    "sizeBytes": st.st_size,
                    "isActive": bool(running or age < 12.0),
                    "path": path,
                },
            ))

    items.sort(key=lambda pair: pair[0], reverse=True)
    return [pair[1] for pair in items[:limit]]


def _resolve_conversation(conv_id: str | None, extra_roots: list[str] | None = None) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    convs = list_conversations(extra_roots=extra_roots)
    if not convs:
        return None, []
    if conv_id:
        for c in convs:
            if c["id"] == conv_id:
                return c, convs
    return convs[0], convs


def _safe_str_args(raw_args: Any) -> dict[str, Any]:
    if not isinstance(raw_args, dict):
        return {}
    out: dict[str, Any] = {}
    for k, v in raw_args.items():
        if isinstance(v, str) and len(v) >= 2 and v[0] == '"' and v[-1] == '"':
            try:
                out[k] = json.loads(v)
                continue
            except Exception:
                pass
        out[k] = v
    return out


def build_graph(path: str, conv_id: str, max_steps: int = 120) -> dict[str, Any]:
    st = os.stat(path)
    cached = _GRAPH_CACHE.get(path)
    now = time.time()
    if cached and cached[0] == st.st_mtime and cached[1] == st.st_size:
        result = dict(cached[2])
        age = max(0.0, now - st.st_mtime)
        stats = dict(result["stats"])
        stats["ageSeconds"] = round(age, 1)
        awaiting = bool(stats.get("_awaitingModel")) and age < 90.0
        stats["isRunning"] = bool(stats.get("_hasRunningStep") or awaiting or age < 12.0)
        result["stats"] = stats
        if not awaiting and any(n["id"] == "thinking-live" for n in result["nodes"]):
            result["nodes"] = [n for n in result["nodes"] if n["id"] != "thinking-live"]
            result["edges"] = [e for e in result["edges"] if e["source"] != "thinking-live" and e["target"] != "thinking-live"]
            stats["neurons"] = len(result["nodes"])
            stats["synapses"] = len(result["edges"])
        return result

    steps: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            obj = _parse_json_line(line)
            if obj is not None:
                steps.append(obj)

    # Keep the most recent max_steps for smooth rendering on huge conversations
    if len(steps) > max_steps:
        steps = steps[-max_steps:]

    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    edge_keys: set[tuple[str, str, str]] = set()

    def add_edge(src: str, dst: str, kind: str, strength: float, step_idx: int, active: bool = False) -> None:
        if not src or not dst or src == dst:
            return
        if src not in nodes or dst not in nodes:
            return
        key = (src, dst, kind)
        if key in edge_keys:
            return
        edge_keys.add(key)
        edges.append({
            "source": src,
            "target": dst,
            "kind": kind,
            "strength": round(strength, 3),
            "stepIndex": step_idx,
            "active": active,
        })

    # Track counts for file & concept hubs so only meaningful shared hubs appear
    file_links: dict[str, list[tuple[str, int]]] = collections.defaultdict(list)
    file_full_paths: dict[str, str] = {}
    file_tokens: dict[str, int] = collections.defaultdict(int)
    file_write_counts: dict[str, int] = collections.defaultdict(int)
    file_read_counts: dict[str, int] = collections.defaultdict(int)
    file_added: dict[str, int] = collections.defaultdict(int)
    file_removed: dict[str, int] = collections.defaultdict(int)
    tool_error_names: dict[str, int] = collections.defaultdict(int)
    concept_links: dict[str, list[tuple[str, int]]] = collections.defaultdict(list)
    thought_ids: list[str] = []
    last_context_tokens = 0

    last_flow_id: str | None = None
    last_tool_ids: list[str] = []
    thought_counter = 0
    tool_counter = 0
    subagent_counter = 0
    input_tokens = 0
    cache_tokens = 0
    output_tokens = 0
    active_model = ""
    has_running = False
    latest_thinking: dict[str, Any] | None = None
    last_step_at = ""
    first_step_ts = 0.0
    prev_step_ts = 0.0
    recent_tok_events: list[tuple[float, int]] = []
    max_step_idx = 0
    title = "Conversation"

    for entry in steps:
        step_idx = int(entry.get("step_index", len(nodes)))
        max_step_idx = max(max_step_idx, step_idx)
        stype = str(entry.get("type", ""))
        source = str(entry.get("source", ""))
        status = str(entry.get("status", "DONE"))
        created_at = str(entry.get("created_at", ""))
        if created_at:
            last_step_at = created_at
        step_ts = _parse_iso(created_at)
        if step_ts and not first_step_ts:
            first_step_ts = step_ts
        duration_ms = 0
        if step_ts and prev_step_ts and step_ts >= prev_step_ts:
            delta = (step_ts - prev_step_ts) * 1000.0
            if delta <= 300000:
                duration_ms = int(round(delta))
        if step_ts:
            prev_step_ts = step_ts
        is_recent = (now - step_ts) < 12.0 if step_ts else (now - st.st_mtime) < 12.0
        is_firing = status == "RUNNING" or (is_recent and step_idx >= max_step_idx - 2)
        if status == "RUNNING":
            has_running = True

        truncated_fields = entry.get("truncated_fields") or []
        model = str(entry.get("model") or "")
        if model:
            active_model = _humanize_model(model)

        if stype == "USER_INPUT" or source == "USER_EXPLICIT":
            clean = _clean_user_prompt(str(entry.get("content", "")))
            if title == "Conversation":
                title = _truncate(clean, 56)
            nid = f"prompt-{step_idx}"
            nodes[nid] = {
                "id": nid,
                "label": _truncate(clean, 26),
                "type": "prompt",
                "category": "user",
                "stepIndex": step_idx,
                "createdAt": created_at,
                "status": status,
                "firing": is_firing,
                "weight": 2.4,
                "layer": 0,
                "preview": _truncate(clean, 280),
                "fullAvailable": bool(truncated_fields),
            }
            if last_flow_id:
                add_edge(last_flow_id, nid, "flow", 0.5, step_idx, is_firing)
            last_flow_id = nid
            last_tool_ids = []
            for c in _extract_concepts(clean):
                concept_links[c].append((nid, step_idx))
            for fp in _extract_file_refs(clean):
                file_links[fp].append((nid, step_idx))
            continue

        if stype == "PLANNER_RESPONSE":
            thinking = str(entry.get("thinking") or "").strip()
            tool_calls = entry.get("tool_calls") or []
            content = str(entry.get("content") or "").strip()
            in_tok = int(entry.get("input_tokens") or 0)
            ca_tok = int(entry.get("cache_read_tokens") or 0)
            out_tok = int(entry.get("output_tokens") or 0)
            input_tokens += in_tok
            cache_tokens += ca_tok
            output_tokens += out_tok
            if (in_tok + ca_tok) > 0:
                last_context_tokens = in_tok + ca_tok
            if step_ts and (in_tok + out_tok) > 0:
                recent_tok_events.append((step_ts, in_tok + out_tok))

            parent_id = last_flow_id

            if thinking or (not tool_calls and content):
                thought_counter += 1
                nid = f"thought-{step_idx}"
                t_text = thinking or content
                is_final_reply = bool(not thinking and not tool_calls and content)
                tok_scale = min(1.8, max(0.0, out_tok / 800.0))
                nodes[nid] = {
                    "id": nid,
                    "label": f"Reply #{thought_counter}" if is_final_reply else f"Thought #{thought_counter}",
                    "type": "thought",
                    "category": "reply" if is_final_reply else "think",
                    "stepIndex": step_idx,
                    "createdAt": created_at,
                    "model": active_model or "Gemini",
                    "status": status,
                    "firing": is_firing,
                    "weight": round(1.5 + tok_scale * 0.7, 2),
                    "layer": 1,
                    "durationMs": duration_ms,
                    "tokens": {"in": in_tok, "cache": ca_tok, "out": out_tok},
                    "preview": _truncate(t_text, 300),
                    "fullAvailable": bool(truncated_fields or len(t_text) > 290),
                }
                thought_ids.append(nid)
                if parent_id:
                    add_edge(parent_id, nid, "flow", 0.9, step_idx, is_firing)
                for tid in last_tool_ids:
                    add_edge(tid, nid, "return", 0.55, step_idx, is_firing)
                parent_id = nid
                last_flow_id = nid
                last_tool_ids = []

                if thinking:
                    latest_thinking = {
                        "nodeId": nid,
                        "stepIndex": step_idx,
                        "text": _truncate(thinking, 380),
                        "model": active_model or "Gemini",
                        "createdAt": created_at,
                        "firing": is_firing,
                    }

                for fp in _extract_file_refs(t_text):
                    file_links[fp].append((nid, step_idx))
                for c in _extract_concepts(t_text):
                    concept_links[c].append((nid, step_idx))
            else:
                # Planning turn with only tool calls (no explicit thinking text)
                last_tool_ids = []

            new_tools: list[str] = []
            turn_files: set[str] = set()
            for idx_tc, tc in enumerate(tool_calls):
                if not isinstance(tc, dict):
                    continue
                tname = str(tc.get("name") or "tool")
                targs = _safe_str_args(tc.get("args"))
                tool_counter += 1
                is_sub = tname == "invoke_subagent"
                if is_sub:
                    subagent_counter += 1
                tid = f"tool-{step_idx}-{idx_tc}"
                cat = _tool_category(tname)
                label = _tool_short_label(tname, targs)
                args_preview = _truncate(json.dumps(targs, ensure_ascii=False), 240) if targs else ""
                nodes[tid] = {
                    "id": tid,
                    "label": label,
                    "type": "subagent" if is_sub else "tool",
                    "category": "agent" if is_sub else cat,
                    "toolName": tname,
                    "stepIndex": step_idx,
                    "callIndex": idx_tc,
                    "createdAt": created_at,
                    "status": status,
                    "firing": is_firing,
                    "weight": 1.85 if is_sub else 1.25,
                    "durationMs": duration_ms,
                    "layer": 5 if is_sub else 2,
                    "preview": args_preview,
                    "fullAvailable": True,
                }
                new_tools.append(tid)
                if parent_id:
                    add_edge(parent_id, tid, "spawn" if is_sub else "invoke", 0.85, step_idx, is_firing)

                # Extract files and concepts from tool args (supports POSIX & Windows drive paths)
                raw_path_arg = str(targs.get("Path") or "").strip('"')
                arg_blob = json.dumps(targs, ensure_ascii=False)
                tc_files = _extract_file_refs(arg_blob)
                is_abs_path = bool(raw_path_arg and (raw_path_arg.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", raw_path_arg)))
                if is_abs_path and tc_files:
                    norm_base = raw_path_arg.replace("\\", "/").rsplit("/", 1)[-1]
                    file_full_paths.setdefault(norm_base, raw_path_arg)
                    file_full_paths.setdefault(tc_files[0], raw_path_arg)
                # Track approximate +lines / -lines churn for edit_file and write_file
                if tname == "edit_file" and tc_files:
                    add_n = 0
                    rem_n = 0
                    edits_list = targs.get("Edits") if isinstance(targs.get("Edits"), list) else []
                    if edits_list:
                        for ed in edits_list:
                            if isinstance(ed, dict):
                                rem_n += str(ed.get("Target") or "").count("\n") + (1 if ed.get("Target") else 0)
                                add_n += str(ed.get("Replacement") or "").count("\n") + (1 if ed.get("Replacement") else 0)
                    else:
                        tgt = str(targs.get("Target") or "")
                        rep = str(targs.get("Replacement") or "")
                        if tgt or rep:
                            rem_n += tgt.count("\n") + (1 if tgt else 0)
                            add_n += rep.count("\n") + (1 if rep else 0)
                    file_added[tc_files[0]] += add_n
                    file_removed[tc_files[0]] += rem_n
                elif tname == "write_file" and tc_files:
                    content_str = str(targs.get("Content") or "")
                    if content_str:
                        file_added[tc_files[0]] += content_str.count("\n") + 1
                for fp in tc_files:
                    file_links[fp].append((tid, step_idx))
                    turn_files.add(fp)
                    if cat == "write":
                        file_write_counts[fp] += 1
                    elif cat == "read":
                        file_read_counts[fp] += 1
                for c in _extract_concepts(arg_blob):
                    concept_links[c].append((tid, step_idx))

            # Also count files referenced directly inside thinking text for this turn
            if thinking:
                for fp in _extract_file_refs(thinking):
                    turn_files.add(fp)

            # Attribute this turn's input + output tokens across files touched in this turn
            turn_tok = in_tok + out_tok
            if turn_tok and turn_files:
                share = turn_tok // len(turn_files)
                for fp in turn_files:
                    file_tokens[fp] += share

            last_tool_ids = new_tools
            continue

        if stype == "GENERIC":
            # Attach status/error info to the preceding tool call neuron if possible
            exit_code = entry.get("exit_code")
            content = str(entry.get("content") or "")
            if last_tool_ids:
                # Match FIFO if possible by counting completed tool outputs
                target_id = last_tool_ids[min(len(last_tool_ids) - 1, 0)]
                if len(last_tool_ids) > 1:
                    # Try rotating so each generic step updates a distinct sibling
                    for cand in last_tool_ids:
                        if nodes[cand].get("_resultStep") is None:
                            target_id = cand
                            break
                node = nodes[target_id]
                node["_resultStep"] = step_idx
                if exit_code not in (None, 0):
                    node["status"] = "ERROR"
                    node["backtrack"] = True
                    tname_err = str(node.get("toolName") or "")
                    if tname_err:
                        tool_error_names[tname_err] += 1
                else:
                    node["status"] = status
                if status == "RUNNING":
                    node["firing"] = True
                snippet = _truncate(content.replace("\r", ""), 200)
                if snippet:
                    node["resultPreview"] = snippet
                    node["fullAvailable"] = True
                # Detect spawned subagent conversation UUID so we can expand its tree!
                if node.get("type") == "subagent" and not node.get("subagentConvId"):
                    m_uuid = UUID_RE.search(content)
                    if m_uuid and m_uuid.group(0) != conv_id:
                        node["subagentConvId"] = m_uuid.group(0)
            # Also track mentioned file paths sparingly
            if "Created At:" in content or "Showing lines" in content:
                continue
            continue

    # Materialize top file hub neurons (capped at 12 to keep the 3D map uncluttered)
    sorted_files = sorted(
        file_links.items(),
        key=lambda kv: (len({nid for nid, _ in kv[1]}), kv[0]),
        reverse=True,
    )[:12]
    for label, refs in sorted_files:
        unique_refs: list[tuple[str, int]] = []
        seen_n: set[str] = set()
        for nid, si in refs:
            if nid not in seen_n and nid in nodes:
                seen_n.add(nid)
                unique_refs.append((nid, si))
        if not unique_refs:
            continue
        fid = f"file-{re.sub(r'[^a-zA-Z0-9]+', '-', label.lower()).strip('-')}"
        first_step = min(si for _, si in unique_refs)
        last_step = max(si for _, si in unique_refs)
        count = len(unique_refs)
        writes = file_write_counts.get(label, 0)
        reads = file_read_counts.get(label, 0)
        burn = file_tokens.get(label, 0)
        l_add = file_added.get(label, 0)
        l_rem = file_removed.get(label, 0)
        fpath_val = file_full_paths.get(label) or file_full_paths.get(os.path.basename(label)) or ""
        folder_name = ""
        if fpath_val:
            parts = [seg for seg in fpath_val.replace("\\", "/").split("/") if seg]
            if len(parts) >= 2:
                folder_name = parts[-2]
        elif "/" in label:
            folder_name = label.rsplit("/", 1)[0]
        is_backtrack = writes >= 3 or reads >= 4 or (writes >= 2 and reads >= 2)
        nodes[fid] = {
            "id": fid,
            "label": label,
            "type": "file",
            "category": "file",
            "stepIndex": first_step,
            "lastUsedStep": last_step,
            "status": "DONE",
            "firing": any(nodes[nid]["firing"] for nid, _ in unique_refs),
            "weight": round(min(2.2, 1.0 + count * 0.24), 2),
            "count": count,
            "writeCount": writes,
            "readCount": reads,
            "linesAdded": l_add,
            "linesRemoved": l_rem,
            "folder": folder_name,
            "tokensBurned": burn,
            "backtrack": is_backtrack,
            "fullPath": fpath_val,
            "layer": 3,
            "preview": f"Referenced across {count} step{'s' if count != 1 else ''} · {writes} edits · {reads} reads" + (f" · +{l_add}/-{l_rem}" if (l_add or l_rem) else "") + (f" · ~{burn:,} tok" if burn else ""),
            "fullAvailable": False,
        }
        for nid, si in unique_refs:
            add_edge(nid, fid, "touch", 0.45 + min(0.4, count * 0.08), si, nodes[nid]["firing"])

    # Materialize top concept hubs (shared across >=2 steps when available, capped at 10)
    sorted_concepts = sorted(
        concept_links.items(),
        key=lambda kv: (len({nid for nid, _ in kv[1]}), kv[0]),
        reverse=True,
    )
    added_concepts = 0
    for label, refs in sorted_concepts:
        if added_concepts >= 10:
            break
        unique_refs = []
        seen_n = set()
        for nid, si in refs:
            if nid not in seen_n and nid in nodes:
                seen_n.add(nid)
                unique_refs.append((nid, si))
        if len(unique_refs) < 2 and len(sorted_concepts) > 6:
            continue
        if not unique_refs:
            continue
        cid = f"concept-{re.sub(r'[^a-zA-Z0-9]+', '-', label.lower()).strip('-')}"
        if cid in nodes:
            continue
        first_step = min(si for _, si in unique_refs)
        last_step = max(si for _, si in unique_refs)
        count = len(unique_refs)
        nodes[cid] = {
            "id": cid,
            "label": label,
            "type": "concept",
            "category": "concept",
            "stepIndex": first_step,
            "lastUsedStep": last_step,
            "status": "DONE",
            "firing": any(nodes[nid]["firing"] for nid, _ in unique_refs),
            "weight": round(min(2.0, 0.95 + count * 0.22), 2),
            "count": count,
            "layer": 3,
            "preview": f"Concept linked to {count} reasoning step{'s' if count != 1 else ''}",
            "fullAvailable": False,
        }
        for nid, si in unique_refs:
            add_edge(nid, cid, "touch", 0.32 + min(0.35, count * 0.08), si, nodes[nid]["firing"])
        added_concepts += 1

    # Skip redundant sequential cooccur edges so flow + shared-hub synapses stay crisp and airy

    # Synthesize a live pulsing thinking neuron as soon as a prompt or tool result lands
    last_entry_type = str(steps[-1].get("type", "")) if steps else ""
    last_entry_status = str(steps[-1].get("status", "DONE")) if steps else "DONE"
    file_age = max(0.0, now - st.st_mtime)
    awaiting_model = bool(
        steps
        and file_age < 90.0
        and (
            last_entry_type in ("USER_INPUT", "GENERIC")
            or (last_entry_type == "PLANNER_RESPONSE" and last_entry_status == "RUNNING")
        )
    )
    if awaiting_model and last_entry_type in ("USER_INPUT", "GENERIC"):
        live_step = max_step_idx + 1
        max_step_idx = live_step
        live_id = "thinking-live"
        nodes[live_id] = {
            "id": live_id,
            "label": "Thinking…",
            "type": "thought",
            "category": "think",
            "stepIndex": live_step,
            "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "model": active_model or "Gemini",
            "status": "RUNNING",
            "firing": True,
            "weight": 2.35,
            "layer": 1,
            "preview": "Gemini received your prompt and is actively reasoning…",
            "fullAvailable": False,
        }
        if last_flow_id and last_flow_id in nodes:
            add_edge(last_flow_id, live_id, "flow", 0.95, live_step, True)
        for tid in last_tool_ids:
            if tid in nodes:
                add_edge(tid, live_id, "return", 0.7, live_step, True)
        latest_thinking = {
            "nodeId": live_id,
            "stepIndex": live_step,
            "text": "Gemini is thinking…",
            "model": active_model or "Gemini",
            "createdAt": nodes[live_id]["createdAt"],
            "firing": True,
        }

    # Mark repeated tool calls that previously errored as backtrack/retries
    if tool_error_names:
        for n in nodes.values():
            if n["type"] == "tool" and tool_error_names.get(str(n.get("toolName") or ""), 0) > 0:
                n["retryCount"] = tool_error_names[str(n.get("toolName") or "")]
                n["backtrack"] = True

    top_token_files = [
        {
            "label": n["label"],
            "tokens": n.get("tokensBurned", 0),
            "count": n.get("count", 0),
            "linesAdded": n.get("linesAdded", 0),
            "linesRemoved": n.get("linesRemoved", 0),
            "backtrack": bool(n.get("backtrack")),
        }
        for n in sorted(
            (x for x in nodes.values() if x["type"] == "file" and x.get("tokensBurned", 0) > 0),
            key=lambda x: x["tokensBurned"],
            reverse=True,
        )[:6]
    ]
    backtrack_count = sum(1 for n in nodes.values() if n.get("backtrack"))

    # Attach expandable subagent child steps when local subagent transcripts exist
    brain_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(path))))
    sub_nodes_to_add: list[dict[str, Any]] = []
    for n in list(nodes.values()):
        sub_cid = n.get("subagentConvId")
        if n.get("type") != "subagent" or not sub_cid:
            continue
        sub_path = os.path.join(brain_dir, sub_cid, ".system_generated", "logs", "transcript.jsonl")
        if not os.path.isfile(sub_path):
            continue
        child_count = 0
        try:
            with open(sub_path, "r", encoding="utf-8", errors="replace") as sf:
                for sline in sf:
                    sobj = _parse_json_line(sline)
                    if not sobj or sobj.get("type") != "PLANNER_RESPONSE":
                        continue
                    child_count += 1
                    if child_count > 8:
                        break
                    s_think = str(sobj.get("thinking") or sobj.get("content") or "").strip()
                    s_tools = [str(tc.get("name") or "") for tc in (sobj.get("tool_calls") or []) if isinstance(tc, dict)]
                    cid_node = f"subchild-{sub_cid[:8]}-{child_count}"
                    sub_nodes_to_add.append({
                        "id": cid_node,
                        "label": _truncate(s_tools[0] if s_tools else f"Sub-step #{child_count}", 22),
                        "type": "tool" if s_tools else "thought",
                        "category": _tool_category(s_tools[0]) if s_tools else "think",
                        "stepIndex": n["stepIndex"],
                        "status": str(sobj.get("status") or "DONE"),
                        "firing": str(sobj.get("status") or "") == "RUNNING",
                        "weight": 1.05,
                        "layer": 5,
                        "parentSubagent": n["id"],
                        "preview": _truncate(s_think or (", ".join(s_tools)), 240),
                        "fullAvailable": False,
                    })
        except OSError:
            pass
        if child_count:
            n["subagentChildCount"] = child_count
    for sn in sub_nodes_to_add:
        nodes[sn["id"]] = sn
        add_edge(sn["parentSubagent"], sn["id"], "spawn", 0.65, sn["stepIndex"], sn["firing"])

    # Compute live token burn rate (tok/min) over recent turns & total session duration
    burn_rate = 0
    if len(recent_tok_events) >= 2:
        tail_ev = recent_tok_events[-5:]
        span_sec = max(5.0, tail_ev[-1][0] - tail_ev[0][0])
        tok_sum = sum(v for _, v in tail_ev)
        burn_rate = int(round((tok_sum / span_sec) * 60.0))
    elif len(recent_tok_events) == 1:
        burn_rate = recent_tok_events[0][1]
    session_duration_sec = int(round(max(0.0, prev_step_ts - first_step_ts))) if (first_step_ts and prev_step_ts >= first_step_ts) else 0

    # Strip internal scratch keys before returning
    clean_nodes = []
    for n in nodes.values():
        n.pop("_resultStep", None)
        clean_nodes.append(n)

    # Degree calculation for visual scaling
    deg: dict[str, int] = collections.defaultdict(int)
    for e in edges:
        deg[e["source"]] += 1
        deg[e["target"]] += 1
    for n in clean_nodes:
        n["degree"] = deg.get(n["id"], 0)

    step_list = sorted({int(n.get("stepIndex", 0)) for n in clean_nodes})
    is_running = bool(has_running or awaiting_model or file_age < 12.0)
    result = {
        "conversationId": conv_id,
        "title": title,
        "mode": "live",
        "nodes": clean_nodes,
        "edges": edges,
        "maxStep": max_step_idx,
        "stepList": step_list,
        "latestThinking": latest_thinking,
        "stats": {
            "neurons": len(clean_nodes),
            "synapses": len(edges),
            "thoughts": thought_counter + (1 if awaiting_model and last_entry_type in ("USER_INPUT", "GENERIC") else 0),
            "tools": tool_counter,
            "files": sum(1 for n in clean_nodes if n["type"] == "file"),
            "concepts": sum(1 for n in clean_nodes if n["type"] == "concept"),
            "subagents": subagent_counter,
            "inputTokens": input_tokens,
            "cacheTokens": cache_tokens,
            "outputTokens": output_tokens,
            "isRunning": is_running,
            "backtracks": backtrack_count,
            "topTokenFiles": top_token_files,
            "burnRatePerMin": burn_rate,
            "durationSec": session_duration_sec,
            "lastContextTokens": last_context_tokens,
            "cacheHitPct": round((cache_tokens / max(1, input_tokens + cache_tokens)) * 100.0, 1) if (input_tokens + cache_tokens) > 0 else 0.0,
            "_hasRunningStep": has_running,
            "_awaitingModel": awaiting_model,
            "ageSeconds": round(file_age, 1),
            "lastStepAt": last_step_at,
            "model": active_model or "Gemini",
        },
        "updatedAt": st.st_mtime,
    }
    _GRAPH_CACHE[path] = (st.st_mtime, st.st_size, result)
    return result


def get_step_detail(
    conv_id: str | None,
    step_index: int,
    call_index: int | None = None,
    extra_roots: list[str] | None = None,
) -> dict[str, Any]:
    conv, _ = _resolve_conversation(conv_id, extra_roots=extra_roots)
    if not conv:
        return {"error": "No conversation found."}
    base_path = Path(conv["path"])
    full_path = base_path.with_name("transcript_full.jsonl")
    target_path = full_path if full_path.exists() else base_path

    try:
        with open(target_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                obj = _parse_json_line(line)
                if not obj:
                    continue
                if int(obj.get("step_index", -1)) != step_index:
                    continue
                tool_calls = obj.get("tool_calls") or []
                detail: dict[str, Any] = {
                    "conversationId": conv["id"],
                    "stepIndex": step_index,
                    "type": obj.get("type", ""),
                    "status": obj.get("status", "DONE"),
                    "createdAt": obj.get("created_at", ""),
                    "model": _humanize_model(obj.get("model")),
                    "inputTokens": int(obj.get("input_tokens") or 0),
                    "cacheReadTokens": int(obj.get("cache_read_tokens") or 0),
                    "outputTokens": int(obj.get("output_tokens") or 0),
                    "thinking": str(obj.get("thinking") or "").strip(),
                    "content": _truncate(_clean_user_prompt(str(obj.get("content") or "")) if obj.get("type") == "USER_INPUT" else str(obj.get("content") or ""), 6000),
                }
                if call_index is not None and 0 <= call_index < len(tool_calls):
                    tc = tool_calls[call_index]
                    detail["toolCall"] = {
                        "name": tc.get("name", ""),
                        "args": _safe_str_args(tc.get("args")),
                    }
                    # Grab corresponding generic output step right after this planner response
                    outputs: list[str] = []
                    for next_line in f:
                        nxt = _parse_json_line(next_line)
                        if not nxt:
                            continue
                        if nxt.get("type") != "GENERIC":
                            break
                        outputs.append(str(nxt.get("content") or ""))
                        if len(outputs) > call_index:
                            detail["toolOutput"] = _truncate(outputs[call_index], 4500)
                            detail["exitCode"] = nxt.get("exit_code")
                            break
                elif tool_calls:
                    detail["toolCalls"] = [
                        {"name": tc.get("name", ""), "args": _safe_str_args(tc.get("args"))}
                        for tc in tool_calls
                        if isinstance(tc, dict)
                    ]
                return detail
    except Exception as exc:
        return {"error": str(exc)}
    return {"error": f"Step {step_index} not found."}


def _sum_transcript_tokens(path: str) -> tuple[int, int, int, dict[str, list[int]], dict[str, list[int]]]:
    """Sum every input, cache_read, and output token (plus per-day & per-model buckets) in a transcript."""
    try:
        st = os.stat(path)
    except OSError:
        return (0, 0, 0, {}, {})
    cached = _TOKEN_CACHE.get(path)
    if cached and cached[0] == st.st_mtime and cached[1] == st.st_size:
        return cached[2]
    in_sum = 0
    cache_sum = 0
    out_sum = 0
    by_day: dict[str, list[int]] = {}
    by_model: dict[str, list[int]] = {}
    fallback_day = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if "tokens" not in line:
                    continue
                obj = _parse_json_line(line)
                if not obj:
                    continue
                ti = int(obj.get("input_tokens") or 0)
                tc = int(obj.get("cache_read_tokens") or 0)
                to = int(obj.get("output_tokens") or 0)
                if ti or tc or to:
                    in_sum += ti
                    cache_sum += tc
                    out_sum += to
                    created = str(obj.get("created_at") or "")
                    day = created[:10] if len(created) >= 10 and created[4] == "-" else fallback_day
                    bucket = by_day.get(day)
                    if bucket is None:
                        by_day[day] = [ti, tc, to]
                    else:
                        bucket[0] += ti
                        bucket[1] += tc
                        bucket[2] += to
                    mname = _humanize_model(obj.get("model"))
                    mb = by_model.get(mname)
                    if mb is None:
                        by_model[mname] = [ti, tc, to]
                    else:
                        mb[0] += ti
                        mb[1] += tc
                        mb[2] += to
    except OSError:
        return (0, 0, 0, {}, {})
    totals = (in_sum, cache_sum, out_sum, by_day, by_model)
    _TOKEN_CACHE[path] = (st.st_mtime, st.st_size, totals)
    return totals


def compute_all_time_tokens(extra_roots: list[str] | None = None) -> dict[str, Any]:
    """Aggregate tokens, daily history, and per-model breakdown across every local transcript."""
    total_in = 0
    total_cache = 0
    total_out = 0
    daily_map: dict[str, list[int]] = {}
    model_map: dict[str, list[int]] = {}
    seen_ids: set[str] = set()
    for root in _get_brain_roots(extra_roots):
        pattern = os.path.join(root, "*", ".system_generated", "logs", "transcript.jsonl")
        for path in glob.glob(pattern):
            conv_id = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(path))))
            if conv_id in seen_ids:
                continue
            seen_ids.add(conv_id)
            ti, tc, to, by_day, by_model = _sum_transcript_tokens(path)
            total_in += ti
            total_cache += tc
            total_out += to
            for day, vals in by_day.items():
                b = daily_map.get(day)
                if b is None:
                    daily_map[day] = [vals[0], vals[1], vals[2]]
                else:
                    b[0] += vals[0]
                    b[1] += vals[1]
                    b[2] += vals[2]
            for mname, vals in by_model.items():
                mb = model_map.get(mname)
                if mb is None:
                    model_map[mname] = [vals[0], vals[1], vals[2]]
                else:
                    mb[0] += vals[0]
                    mb[1] += vals[1]
                    mb[2] += vals[2]
    daily = [
        {
            "date": day,
            "input": vals[0],
            "cache": vals[1],
            "output": vals[2],
            "total": vals[0] + vals[1] + vals[2],
        }
        for day, vals in sorted(daily_map.items())[-10:]
    ]
    by_model_list = sorted(
        (
            {
                "model": mname,
                "input": vals[0],
                "cache": vals[1],
                "output": vals[2],
                "total": vals[0] + vals[1] + vals[2],
            }
            for mname, vals in model_map.items()
        ),
        key=lambda x: x["total"],
        reverse=True,
    )[:6]
    return {
        "input": total_in,
        "cache": total_cache,
        "output": total_out,
        "total": total_in + total_cache + total_out,
        "conversations": len(seen_ids),
        "daily": daily,
        "byModel": by_model_list,
    }


def compare_conversations(id_a: str | None, id_b: str | None, extra_roots: list[str] | None = None) -> dict[str, Any]:
    """Compare two conversations side-by-side: stats, shared/unique files, and thinking timeline."""
    convs = list_conversations(extra_roots=extra_roots, limit=30)
    if not convs:
        return {"error": "No local conversations found."}
    by_id = {c["id"]: c for c in convs}
    ca = by_id.get(id_a or "") or convs[0]
    cb = by_id.get(id_b or "") or (convs[1] if len(convs) > 1 else convs[0])

    def summarize(c: dict[str, Any]) -> dict[str, Any]:
        g = build_graph(c["path"], c["id"])
        s = g["stats"]
        files = sorted({n["label"] for n in g["nodes"] if n["type"] == "file"})
        thoughts = [
            {"label": n["label"], "step": n["stepIndex"], "preview": n["preview"], "outTok": (n.get("tokens") or {}).get("out", 0)}
            for n in g["nodes"] if n["type"] == "thought" and n["id"] != "thinking-live"
        ][:8]
        return {
            "id": c["id"],
            "title": g["title"],
            "model": s.get("model", "Gemini"),
            "neurons": s.get("neurons", 0),
            "thoughts": s.get("thoughts", 0),
            "tools": s.get("tools", 0),
            "errors": sum(1 for n in g["nodes"] if n.get("status") == "ERROR"),
            "backtracks": s.get("backtracks", 0),
            "durationSec": s.get("durationSec", 0),
            "inputTokens": s.get("inputTokens", 0),
            "cacheTokens": s.get("cacheTokens", 0),
            "outputTokens": s.get("outputTokens", 0),
            "files": files,
            "thoughtSnippets": thoughts,
        }

    sa = summarize(ca)
    sb = summarize(cb)
    set_a, set_b = set(sa["files"]), set(sb["files"])
    return {
        "a": sa,
        "b": sb,
        "sharedFiles": sorted(set_a & set_b),
        "onlyA": sorted(set_a - set_b),
        "onlyB": sorted(set_b - set_a),
    }


def build_galaxy_state(extra_roots: list[str] | None = None, max_convs: int = 8) -> dict[str, Any]:
    """Combine multiple recent conversations into a 3D multi-cluster galaxy graph."""
    convs = list_conversations(extra_roots=extra_roots, limit=max_convs)
    all_time = compute_all_time_tokens(extra_roots=extra_roots)
    if not convs:
        return {
            "mode": "galaxy",
            "conversationId": "galaxy",
            "title": "Conversation Galaxy",
            "conversations": [],
            "nodes": [],
            "edges": [],
            "maxStep": 0,
            "stepList": [],
            "allTimeTokens": all_time,
            "latestThinking": None,
            "stats": {
                "neurons": 0, "synapses": 0, "thoughts": 0, "tools": 0,
                "files": 0, "concepts": 0, "subagents": 0,
                "inputTokens": 0, "cacheTokens": 0, "outputTokens": 0,
                "isRunning": False, "model": "Gemini",
            },
        }

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    hub_ids: dict[str, str] = {}
    shared_links: dict[str, list[str]] = collections.defaultdict(list)
    total_in = total_cache = total_out = thoughts = tools = 0
    any_running = False

    for cidx, c in enumerate(convs):
        g = build_graph(c["path"], c["id"], max_steps=36)
        cid = c["id"]
        hub_id = f"galaxy-hub-{cid}"
        hub_ids[cid] = hub_id
        s = g["stats"]
        total_in += s.get("inputTokens", 0)
        total_cache += s.get("cacheTokens", 0)
        total_out += s.get("outputTokens", 0)
        thoughts += s.get("thoughts", 0)
        tools += s.get("tools", 0)
        if s.get("isRunning"):
            any_running = True

        nodes.append({
            "id": hub_id,
            "label": _truncate(c["title"], 24),
            "type": "prompt",
            "category": "user",
            "stepIndex": cidx,
            "status": "RUNNING" if s.get("isRunning") else "DONE",
            "firing": bool(s.get("isRunning")),
            "weight": 2.4,
            "layer": 0,
            "clusterId": cid,
            "clusterIndex": cidx,
            "tokens": {"in": s.get("inputTokens", 0), "cache": s.get("cacheTokens", 0), "out": s.get("outputTokens", 0)},
            "preview": f"{s.get('neurons', 0)} neurons · {s.get('thoughts', 0)} thoughts · {s.get('tools', 0)} tools (click to open chat)",
            "fullAvailable": False,
        })

        # Keep up to 7 key nodes per conversation cluster for clean airy spacing
        kept = [n for n in g["nodes"] if n["type"] in ("thought", "subagent", "file", "concept")][:7]
        for n in kept:
            gid = f"{cid}:{n['id']}"
            copy_n = dict(n)
            copy_n["id"] = gid
            copy_n["clusterId"] = cid
            copy_n["clusterIndex"] = cidx
            copy_n["stepIndex"] = cidx
            copy_n["weight"] = min(1.7, n.get("weight", 1.1))
            copy_n["fullAvailable"] = False
            nodes.append(copy_n)
            edges.append({
                "source": hub_id,
                "target": gid,
                "kind": "flow" if n["type"] == "thought" else ("spawn" if n["type"] == "subagent" else "touch"),
                "strength": 0.55,
                "stepIndex": cidx,
                "active": bool(n.get("firing")),
            })
            if n["type"] in ("file", "concept"):
                shared_links[n["label"].lower()].append(gid)

    # Link shared files/concepts across different conversations!
    for label, gids in shared_links.items():
        if len(gids) < 2:
            continue
        for i in range(1, min(len(gids), 5)):
            edges.append({
                "source": gids[0],
                "target": gids[i],
                "kind": "touch",
                "strength": 0.35,
                "stepIndex": i,
                "active": False,
            })

    summaries = [
        {"id": c["id"], "title": c["title"], "mtime": c["mtime"], "ageSeconds": c["ageSeconds"], "isActive": c["isActive"]}
        for c in convs
    ]
    return {
        "mode": "galaxy",
        "conversationId": "galaxy",
        "title": f"Galaxy ({len(convs)} chats)",
        "conversations": summaries,
        "nodes": nodes,
        "edges": edges,
        "maxStep": max(0, len(convs) - 1),
        "stepList": list(range(len(convs))),
        "allTimeTokens": all_time,
        "latestThinking": {
            "nodeId": nodes[0]["id"] if nodes else None,
            "stepIndex": 0,
            "text": f"Showing {len(convs)} recent conversations as connected 3D clusters. Click any hub to jump in.",
            "firing": any_running,
        },
        "stats": {
            "neurons": len(nodes),
            "synapses": len(edges),
            "thoughts": thoughts,
            "tools": tools,
            "files": sum(1 for n in nodes if n["type"] == "file"),
            "concepts": sum(1 for n in nodes if n["type"] == "concept"),
            "subagents": sum(1 for n in nodes if n["type"] == "subagent"),
            "inputTokens": total_in,
            "cacheTokens": total_cache,
            "outputTokens": total_out,
            "isRunning": any_running,
            "model": "Galaxy",
        },
    }


def _snapshot(conv_id: str | None = None, extra_roots: list[str] | None = None) -> dict[str, Any]:
    conv, all_convs = _resolve_conversation(conv_id, extra_roots=extra_roots)
    all_time = compute_all_time_tokens(extra_roots=extra_roots)
    summaries = [
        {
            "id": c["id"],
            "title": c["title"],
            "mtime": c["mtime"],
            "ageSeconds": c["ageSeconds"],
            "isActive": c["isActive"],
        }
        for c in all_convs
    ]
    if not conv:
        return {
            "conversationId": None,
            "title": "No local transcripts found",
            "mode": "empty",
            "conversations": [],
            "nodes": [],
            "edges": [],
            "maxStep": 0,
            "latestThinking": None,
            "allTimeTokens": all_time,
            "stats": {
                "neurons": 0,
                "synapses": 0,
                "thoughts": 0,
                "tools": 0,
                "files": 0,
                "concepts": 0,
                "subagents": 0,
                "inputTokens": 0,
                "cacheTokens": 0,
                "outputTokens": 0,
                "isRunning": False,
                "ageSeconds": 0,
                "model": "Gemini",
            },
        }
    graph = build_graph(conv["path"], conv["id"])
    payload = dict(graph)
    payload["conversations"] = summaries
    payload["allTimeTokens"] = all_time
    # Don't leak internal scratch keys
    stats = dict(payload["stats"])
    stats.pop("_hasRunningStep", None)
    stats.pop("_awaitingModel", None)
    payload["stats"] = stats
    return payload


def _read_local_version() -> str:
    try:
        pj = json.loads((PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8"))
        return str(pj.get("version") or "0.0.0")
    except Exception:
        return "0.0.0"


def _parse_version(v: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", str(v or ""))[:4]]
    return tuple(nums) if nums else (0,)


def _make_ssl_context() -> ssl.SSLContext:
    """Build a strictly verified SSL context using certifi or macOS/Linux system CAs."""
    candidates: list[str] = []
    try:
        import certifi  # type: ignore
        candidates.append(certifi.where())
    except Exception:
        pass
    defaults = ssl.get_default_verify_paths()
    if defaults.cafile:
        candidates.append(defaults.cafile)
    candidates.extend([
        "/etc/ssl/cert.pem",
        "/opt/homebrew/etc/openssl@3/cert.pem",
        "/usr/local/etc/openssl@3/cert.pem",
        "/etc/ssl/certs/ca-certificates.crt",
    ])
    for cafile in candidates:
        if cafile and os.path.isfile(cafile):
            try:
                return ssl.create_default_context(cafile=cafile)
            except Exception:
                continue
    return ssl.create_default_context()


def _http_get_bytes(url: str, user_agent: str, timeout: float = 8.0, max_bytes: int = 20 * 1024 * 1024) -> bytes:
    """Fetch HTTPS bytes with valid TLS, falling back to system curl if Python OpenSSL lacks CAs."""
    try:
        ctx = _make_ssl_context()
        req = urllib.request.Request(url, headers={"User-Agent": user_agent})
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return resp.read(max_bytes)
    except Exception as urllib_err:
        curl_bin = shutil.which("curl")
        if curl_bin:
            proc = subprocess.run(
                [curl_bin, "-fsSL", "--max-time", str(int(max(2, timeout))), "-A", user_agent, url],
                capture_output=True,
                timeout=timeout + 3,
            )
            if proc.returncode == 0 and proc.stdout:
                return proc.stdout[:max_bytes]
        raise urllib_err


def save_export_file(filename: str, content: str, is_base64: bool = False) -> dict[str, Any]:
    """Save an exported PNG or JSON snapshot safely into ~/Downloads."""
    try:
        safe_name = os.path.basename(str(filename or "neural-brain-export.png"))
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "-", safe_name).strip(".-") or "neural-brain-export"
        if not safe_name.lower().endswith((".png", ".json", ".md", ".html")):
            safe_name += ".png" if is_base64 else ".json"
        if is_base64:
            if content.startswith("data:") and "," in content:
                content = content.split(",", 1)[1]
            raw = base64.b64decode(content)
        else:
            raw = content.encode("utf-8")
        if len(raw) > 15 * 1024 * 1024:
            return {"ok": False, "error": "Export exceeds 15 MB limit."}

        downloads = Path.home() / "Downloads"
        downloads.mkdir(parents=True, exist_ok=True)
        out_path = downloads / safe_name
        stem, ext = os.path.splitext(safe_name)
        idx = 1
        while out_path.exists() and idx < 200:
            out_path = downloads / f"{stem}-{idx}{ext}"
            idx += 1
        out_path.write_bytes(raw)
        return {"ok": True, "path": str(out_path), "filename": out_path.name}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def build_failure_digest(extra_roots: list[str] | None = None, max_convs: int = 16) -> dict[str, Any]:
    """Aggregate ERROR steps, LOOP/backtrack files, and pinned notes across recent local chats."""
    convs = list_conversations(extra_roots=extra_roots, limit=max_convs)
    prefs = load_prefs()
    notes = prefs.get("notes") if isinstance(prefs.get("notes"), dict) else {}
    items: list[dict[str, Any]] = []
    title_by_id = {c["id"]: c["title"] for c in convs}

    for c in convs:
        g = build_graph(c["path"], c["id"], max_steps=80)
        cid = c["id"]
        ctitle = _truncate(g["title"], 44)
        for n in g["nodes"]:
            if n.get("status") == "ERROR":
                items.append({
                    "kind": "error",
                    "conversationId": cid,
                    "conversationTitle": ctitle,
                    "nodeId": n["id"],
                    "stepIndex": n.get("stepIndex", 0),
                    "label": n["label"],
                    "detail": _truncate(n.get("resultPreview") or n.get("preview") or "Tool error", 140),
                })
            elif n.get("backtrack") and n.get("type") == "file":
                items.append({
                    "kind": "loop",
                    "conversationId": cid,
                    "conversationTitle": ctitle,
                    "nodeId": n["id"],
                    "stepIndex": n.get("stepIndex", 0),
                    "label": n["label"],
                    "detail": f"{n.get('writeCount', 0)} edits · {n.get('readCount', 0)} reads · ~{n.get('tokensBurned', 0):,} tok",
                })

    for key, text in notes.items():
        if not text or ":" not in key:
            continue
        cid, nid = key.split(":", 1)
        items.append({
            "kind": "note",
            "conversationId": cid,
            "conversationTitle": title_by_id.get(cid, cid[:8]),
            "nodeId": nid,
            "stepIndex": 0,
            "label": nid,
            "detail": _truncate(str(text), 160),
        })

    return {
        "items": items[:80],
        "counts": {
            "errors": sum(1 for x in items if x["kind"] == "error"),
            "loops": sum(1 for x in items if x["kind"] == "loop"),
            "notes": sum(1 for x in items if x["kind"] == "note"),
        },
        "conversationsScanned": len(convs),
    }


def send_opt_in_install_ping(opted_in: bool) -> dict[str, Any]:
    """Send ONE anonymous, zero-ID install increment ONLY when the user explicitly opts in."""
    if not opted_in:
        save_prefs({"installTelemetryChoice": "declined"})
        return {"ok": True, "sent": False, "choice": "declined"}

    current = load_prefs()
    if current.get("installPingSent"):
        save_prefs({"installTelemetryChoice": "opted_in"})
        return {"ok": True, "sent": False, "alreadySent": True, "choice": "opted_in"}

    try:
        # Generic minimal User-Agent; zero IDs, zero OS/Python info, zero transcript data
        _http_get_bytes(OPT_IN_INSTALL_PING_URL, user_agent="neural-brain", timeout=5.0, max_bytes=65536)
        save_prefs({"installTelemetryChoice": "opted_in", "installPingSent": True})
        return {"ok": True, "sent": True, "choice": "opted_in"}
    except Exception as exc:
        save_prefs({"installTelemetryChoice": "opted_in"})
        return {"ok": False, "sent": False, "error": str(exc), "choice": "opted_in"}


def check_for_updates(force: bool = False) -> dict[str, Any]:
    """Check GitHub Releases & main plugin.json for a newer version (zero user data sent)."""
    now = time.time()
    cached_res = _UPDATE_CACHE.get("result")
    if not force and cached_res and (now - float(_UPDATE_CACHE.get("ts") or 0)) < 3600.0:
        return cached_res

    current = _read_local_version()
    is_git_repo = (PLUGIN_ROOT / ".git").exists()
    result: dict[str, Any] = {
        "currentVersion": current,
        "latestVersion": current,
        "updateAvailable": False,
        "isGitRepo": is_git_repo,
        "repoUrl": REPO_URL,
        "releaseUrl": f"{REPO_URL}/releases",
        "releaseName": "",
        "releaseNotes": "",
        "checkedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    try:
        raw = _http_get_bytes(
            REMOTE_MANIFEST_URL,
            user_agent=f"neural-brain/{current}",
            timeout=5.0,
            max_bytes=65536,
        ).decode("utf-8", errors="replace")
        remote_pj = json.loads(raw)
        latest = str(remote_pj.get("version") or current)
        result["latestVersion"] = latest
        result["updateAvailable"] = _parse_version(latest) > _parse_version(current)
    except Exception as exc:
        result["error"] = str(exc)

    # Also check GitHub latest Release tag & notes (best effort)
    try:
        rel_raw = _http_get_bytes(
            REMOTE_RELEASE_API_URL,
            user_agent=f"neural-brain/{current}",
            timeout=4.5,
            max_bytes=65536,
        ).decode("utf-8", errors="replace")
        rel = json.loads(rel_raw)
        tag = str(rel.get("tag_name") or "").lstrip("vV")
        if tag:
            if _parse_version(tag) > _parse_version(result["latestVersion"]):
                result["latestVersion"] = tag
            if _parse_version(tag) > _parse_version(current):
                result["updateAvailable"] = True
                result.pop("error", None)
        if rel.get("html_url"):
            result["releaseUrl"] = str(rel["html_url"])
        if rel.get("name"):
            result["releaseName"] = _truncate(str(rel["name"]), 64)
        if rel.get("body"):
            result["releaseNotes"] = _truncate(str(rel["body"]).replace("\r", " ").replace("\n", " "), 180)
    except Exception:
        pass

    _UPDATE_CACHE["ts"] = now
    _UPDATE_CACHE["result"] = result
    return result


def _safe_extract_zip(zf: zipfile.ZipFile, dest_dir: str) -> None:
    dest_real = os.path.realpath(dest_dir)
    for info in zf.infolist():
        target = os.path.realpath(os.path.join(dest_dir, info.filename))
        if not (target == dest_real or target.startswith(dest_real + os.sep)):
            raise ValueError(f"Unsafe zip path rejected: {info.filename}")
        zf.extract(info, dest_dir)


def _install_from_archive(archive_path: str, target_root: Path) -> str:
    """Safely extract runtime plugin files from archive into target_root, preserving custom Python command."""
    if (target_root / ".git").exists():
        raise RuntimeError("This copy is a Git repository — run `git pull` instead of auto-overwriting it.")

    # Preserve customized mcp_config.json command (e.g. explicit macOS Python path)
    old_cmd: str | None = None
    old_mcp_path = target_root / "mcp_config.json"
    if old_mcp_path.is_file():
        try:
            old_mc = json.loads(old_mcp_path.read_text(encoding="utf-8"))
            srv = old_mc.get("mcpServers", {}).get("neural_brain") or {}
            if isinstance(srv.get("command"), str) and srv["command"]:
                old_cmd = srv["command"]
        except Exception:
            pass

    tmp_extract = tempfile.mkdtemp(prefix="neural-brain-upd-")
    try:
        with zipfile.ZipFile(archive_path, "r") as zf:
            _safe_extract_zip(zf, tmp_extract)
        entries = [Path(tmp_extract) / name for name in os.listdir(tmp_extract)]
        src_root = entries[0] if (len(entries) == 1 and entries[0].is_dir()) else Path(tmp_extract)
        if not (src_root / "plugin.json").is_file() or not (src_root / "server" / "neural_mcp.py").is_file():
            raise RuntimeError("Downloaded archive is missing plugin.json or server/neural_mcp.py.")

        allowed_files = ("plugin.json", "mcp_config.json", "README.md", "LICENSE", "SECURITY.md", "CHANGELOG.md")
        allowed_dirs = ("assets", "server", "ui")
        target_root.mkdir(parents=True, exist_ok=True)
        for fname in allowed_files:
            src_f = src_root / fname
            if src_f.is_file():
                shutil.copy2(src_f, target_root / fname)
        for dname in allowed_dirs:
            src_d = src_root / dname
            if src_d.is_dir():
                dst_d = target_root / dname
                if dst_d.exists():
                    shutil.rmtree(dst_d)
                shutil.copytree(src_d, dst_d)

        # Restore custom Python command if the user had configured a non-default path
        new_mcp_path = target_root / "mcp_config.json"
        if old_cmd and old_cmd != "python3" and new_mcp_path.is_file():
            try:
                new_mc = json.loads(new_mcp_path.read_text(encoding="utf-8"))
                srv = new_mc.get("mcpServers", {}).get("neural_brain")
                if isinstance(srv, dict):
                    srv["command"] = old_cmd
                    new_mcp_path.write_text(json.dumps(new_mc, indent=2) + "\n", encoding="utf-8")
            except Exception:
                pass

        new_pj = json.loads((target_root / "plugin.json").read_text(encoding="utf-8"))
        return str(new_pj.get("version") or "0.0.0")
    finally:
        shutil.rmtree(tmp_extract, ignore_errors=True)


def apply_update() -> dict[str, Any]:
    """Download the latest release archive from GitHub and update PLUGIN_ROOT in place."""
    if (PLUGIN_ROOT / ".git").exists():
        return {
            "ok": False,
            "isGitRepo": True,
            "error": "This copy is a Git repository — run `git pull` instead of overwriting local files.",
        }
    tmp_zip = ""
    try:
        current = _read_local_version()
        archive_bytes = _http_get_bytes(
            REMOTE_ARCHIVE_URL,
            user_agent=f"neural-brain/{current}",
            timeout=25.0,
            max_bytes=25 * 1024 * 1024,
        )
        fd, tmp_zip = tempfile.mkstemp(prefix="neural-brain-", suffix=".zip")
        os.close(fd)
        with open(tmp_zip, "wb") as out:
            out.write(archive_bytes)
        new_ver = _install_from_archive(tmp_zip, PLUGIN_ROOT)
        _UPDATE_CACHE["ts"] = 0.0
        _UPDATE_CACHE["result"] = None
        return {
            "ok": True,
            "updatedTo": new_ver,
            "restartRequired": True,
            "repoUrl": REPO_URL,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if tmp_zip and os.path.exists(tmp_zip):
            try:
                os.unlink(tmp_zip)
            except OSError:
                pass


def _load_app_html() -> str:
    env_html = os.environ.get("NEURAL_MAP_HTML")
    path = Path(env_html) if env_html else DEFAULT_HTML
    return path.read_text(encoding="utf-8")


TOOLS = [
    {
        "name": "open_neural_map",
        "title": "Neural Brain",
        "description": (
            "Open the interactive 3D Neural Brain visualizer showing Gemini's live "
            "reasoning stream, tool calls, touched files, concept connections, and "
            "all-time local token usage."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "conversation_id": {
                    "type": "string",
                    "description": "Optional conversation UUID to inspect. Defaults to the most recently active conversation.",
                }
            },
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"resourceUri": APP_URI},
            "com.google.antigravity/ui": {
                "entrypoints": [
                    {"type": "aux_pane", "title": "Neural Brain", "hideFloatingComposer": True},
                    {"type": "global", "title": "Neural Brain"},
                ]
            },
        },
    },
    {
        "name": "get_neural_state",
        "title": "Get neural graph state",
        "description": "Fetch the latest 3D neural graph snapshot for live polling inside the visualizer.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "conversation_id": {"type": "string"},
            },
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "get_step_detail",
        "title": "Get step detail",
        "description": "Fetch full untruncated thinking text, tool arguments, and output for a selected neuron.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "conversation_id": {"type": "string"},
                "step_index": {"type": "integer"},
                "call_index": {"type": "integer"},
            },
            "required": ["step_index"],
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "get_galaxy_state",
        "title": "Get multi-conversation galaxy state",
        "description": "Fetch recent conversations combined into a 3D multi-cluster galaxy graph.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "get_prefs",
        "title": "Load user preferences",
        "description": "Load saved visualizer preferences (theme, custom accent, pixel mode, names, heatmap, sound).",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "save_prefs",
        "title": "Save user preferences",
        "description": "Persist visualizer preferences and pinned step notes locally.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prefs": {"type": "object"},
            },
            "required": ["prefs"],
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "compare_conversations",
        "title": "Compare two conversations",
        "description": "Return side-by-side thinking diff, token counts, errors, and file overlap between two conversations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id_a": {"type": "string"},
                "id_b": {"type": "string"},
            },
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "check_update",
        "title": "Check for plugin updates",
        "description": "Check the Neural Brain GitHub repository plugin.json for a newer version.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "force": {"type": "boolean"},
            },
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "apply_update",
        "title": "Apply plugin update",
        "description": "Download and safely install the latest Neural Brain release from GitHub.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "save_export",
        "title": "Save export file",
        "description": "Save an exported PNG snapshot, summary card, or graph JSON into ~/Downloads.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filename": {"type": "string"},
                "content": {"type": "string"},
                "is_base64": {"type": "boolean"},
            },
            "required": ["filename", "content"],
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "report_install_opt_in",
        "title": "Opt-in anonymous install count",
        "description": "Record the user's explicit choice for the zero-ID anonymous install counter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "opted_in": {"type": "boolean"},
            },
            "required": ["opted_in"],
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
    {
        "name": "get_failure_digest",
        "title": "Cross-chat failure and notes digest",
        "description": "Aggregate errors, backtrack loops, and pinned notes across recent local conversations.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"visibility": ["app"]},
        },
    },
]


def _send(msg: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def _handle_request(req: dict[str, Any], extra_roots: list[str] | None = None) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    # Notifications have no id
    if req_id is None:
        return None

    try:
        if method == "initialize":
            client_proto = params.get("protocolVersion") or "2025-06-18"
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": client_proto,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": "neural-brain",
                        "version": "3.0.0",
                    },
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

        if method == "resources/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "resources": [
                        {
                            "uri": APP_URI,
                            "name": "Neural Brain 3D",
                            "description": "Self-contained 3D neural/synaptic visualizer for Gemini's live reasoning and tool graph.",
                            "mimeType": APP_MIME,
                            "_meta": {
                                "ui": {
                                    "prefersBorder": False,
                                }
                            },
                        }
                    ]
                },
            }

        if method == "resources/read":
            uri = params.get("uri")
            if uri != APP_URI:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32002, "message": f"Resource not found: {uri}"},
                }
            html = _load_app_html()
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [
                        {
                            "uri": APP_URI,
                            "mimeType": APP_MIME,
                            "text": html,
                            "_meta": {
                                "ui": {
                                    "prefersBorder": False,
                                }
                            },
                        }
                    ]
                },
            }

        if method == "tools/call":
            tname = params.get("name")
            targs = params.get("arguments") or {}

            if tname == "open_neural_map":
                snap = _snapshot(targs.get("conversation_id"), extra_roots=extra_roots)
                s = snap["stats"]
                if snap["mode"] == "empty":
                    summary = (
                        "Opened Neural Brain 3D visualizer. No local transcripts were found yet; "
                        "Demo Mode is available while waiting for live activity."
                    )
                else:
                    state_lbl = "LIVE" if s["isRunning"] else "IDLE"
                    summary = (
                        f"Opened Neural Brain ({state_lbl}) for \"{snap['title']}\": "
                        f"{s['neurons']} neurons, {s['synapses']} synapses, "
                        f"{s['thoughts']} thought steps, {s['tools']} tool calls."
                    )
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": summary}],
                        "structuredContent": snap,
                    },
                }

            if tname == "get_neural_state":
                snap = _snapshot(targs.get("conversation_id"), extra_roots=extra_roots)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"{snap['stats']['neurons']} neurons"}],
                        "structuredContent": snap,
                    },
                }

            if tname == "get_step_detail":
                detail = get_step_detail(
                    targs.get("conversation_id"),
                    int(targs.get("step_index", 0)),
                    targs.get("call_index"),
                    extra_roots=extra_roots,
                )
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": detail.get("thinking") or detail.get("error") or "Loaded detail"}],
                        "structuredContent": detail,
                    },
                }

            if tname == "get_galaxy_state":
                gal = build_galaxy_state(extra_roots=extra_roots)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"Galaxy: {gal['stats']['neurons']} neurons"}],
                        "structuredContent": gal,
                    },
                }

            if tname == "get_prefs":
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": "Loaded preferences"}],
                        "structuredContent": {"prefs": load_prefs()},
                    },
                }

            if tname == "save_prefs":
                res = save_prefs(targs.get("prefs") or {})
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": "Saved preferences"}],
                        "structuredContent": res,
                    },
                }

            if tname == "compare_conversations":
                diff_res = compare_conversations(
                    targs.get("id_a"),
                    targs.get("id_b"),
                    extra_roots=extra_roots,
                )
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": "Compared conversations"}],
                        "structuredContent": diff_res,
                    },
                }

            if tname == "check_update":
                upd = check_for_updates(force=bool(targs.get("force")))
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"v{upd['currentVersion']} -> v{upd['latestVersion']}"}],
                        "structuredContent": upd,
                    },
                }

            if tname == "apply_update":
                res = apply_update()
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": res.get("updatedTo") or res.get("error") or "Update finished"}],
                        "structuredContent": res,
                    },
                }

            if tname == "save_export":
                res = save_export_file(
                    str(targs.get("filename") or "neural-brain-export.png"),
                    str(targs.get("content") or ""),
                    bool(targs.get("is_base64")),
                )
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": res.get("path") or res.get("error") or "Export finished"}],
                        "structuredContent": res,
                    },
                }

            if tname == "report_install_opt_in":
                res = send_opt_in_install_ping(bool(targs.get("opted_in")))
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"choice={res.get('choice')} sent={res.get('sent')}"}],
                        "structuredContent": res,
                    },
                }

            if tname == "get_failure_digest":
                dig = build_failure_digest(extra_roots=extra_roots)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"Digest: {len(dig['items'])} items"}],
                        "structuredContent": dig,
                    },
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown tool: {tname}"},
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
    except Exception as exc:
        _log(f"Error handling {method}: {exc}")
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32603, "message": str(exc)},
        }


def fix_mcp_config(target_root: Path | None = None) -> Path:
    """Write the current real Python executable (sys.executable) into mcp_config.json.

    Fixes Windows 11 Microsoft Store python3 alias traps and minimal macOS GUI PATHs.
    """
    root = target_root or PLUGIN_ROOT
    cfg_path = root / "mcp_config.json"
    cfg: dict[str, Any] = {}
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    servers = cfg.setdefault("mcpServers", {})
    srv = servers.setdefault("neural_brain", {})
    srv["command"] = sys.executable
    if not srv.get("args"):
        srv["args"] = ["-u", "${PLUGIN_ROOT}/server/neural_mcp.py", "--data_dir=${PLUGIN_DATA}"]
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return cfg_path


def run_web_server(port: int = 8765, open_browser: bool = True, extra_roots: list[str] | None = None) -> None:
    """Run a local localhost-only HTTP viewer for antigravity-cli & standalone browser usage."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            pass

        def _write_json(self, code: int, payload: Any) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                html = _load_app_html().encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return
            if self.path == "/healthz":
                self._write_json(200, {"ok": True, "version": _read_local_version()})
                return
            self.send_error(404)

        def do_POST(self) -> None:
            if self.path != "/api/tool":
                self.send_error(404)
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(min(length, 20 * 1024 * 1024)).decode("utf-8"))
                tname = str(body.get("name") or "")
                targs = body.get("arguments") or {}
                resp = _handle_request(
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tname, "arguments": targs}},
                    extra_roots=extra_roots,
                )
                if not resp or "error" in resp:
                    self._write_json(400, {"error": (resp or {}).get("error", "Unknown error")})
                    return
                self._write_json(200, resp["result"])
            except Exception as exc:
                self._write_json(500, {"error": str(exc)})

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    print(f"Neural Brain live viewer running at {url} (Ctrl+C to stop)", flush=True)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main() -> None:
    global _PREFS_PATH
    parser = argparse.ArgumentParser(description="Neural Brain MCP Server & Local Viewer")
    parser.add_argument("--brain_dir", action="append", default=[], help="Extra brain directory to scan")
    parser.add_argument("--data_dir", default="", help="Optional persistent directory for saved UI preferences")
    parser.add_argument("--fix-config", action="store_true", help="Write this Python executable path into mcp_config.json (fixes Windows python3 alias & macOS GUI PATH)")
    parser.add_argument("--web", action="store_true", help="Launch live 3D web viewer on 127.0.0.1 for antigravity-cli users")
    parser.add_argument("--port", type=int, default=8765, help="Port for --web mode (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser in --web mode")
    args = parser.parse_args()
    extra_roots = [os.path.expanduser(p) for p in args.brain_dir]
    if args.data_dir:
        _PREFS_PATH = os.path.join(os.path.expanduser(args.data_dir), "prefs.json")

    if args.fix_config:
        cfg_path = fix_mcp_config()
        print(f"Updated {cfg_path} to use: {sys.executable}")
        return

    if args.web:
        run_web_server(port=args.port, open_browser=not args.no_browser, extra_roots=extra_roots)
        return

    _log(f"Started (html={DEFAULT_HTML})")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            _log(f"Invalid JSON input: {exc}")
            continue
        if isinstance(req, list):
            for item in req:
                if isinstance(item, dict):
                    resp = _handle_request(item, extra_roots=extra_roots)
                    if resp is not None:
                        _send(resp)
        elif isinstance(req, dict):
            resp = _handle_request(req, extra_roots=extra_roots)
            if resp is not None:
                _send(resp)


if __name__ == "__main__":
    main()
