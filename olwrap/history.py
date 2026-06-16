"""
history.py — per-agent chat session persistence.

Directory layout (under each agent's folder):
    ~/.ollama_wrapper/agents/<agent>/history/<session_name>.json

Each session file is a JSON object:
    {
        "session_name": "my-session",
        "agent":        "coder",
        "model":        "llama3",
        "created_at":   "2025-01-01T12:00:00",
        "updated_at":   "2025-01-01T12:30:00",
        "messages":     [ {"role": "...", "content": "..."}, ... ]
    }

Token counting uses a simple character-based heuristic (~4 chars per token)
when the exact prompt-eval count is unavailable, which is accurate enough for
the context-window warning.
"""

import json
import ollama
from datetime import datetime
from pathlib import Path
from typing import Optional

from olwrap.paths import get_agent_history_directory
from olwrap.exceptions import (SessionNotFoundError, SessionAlreadyExistsError, 
                               HistoryCorruptedError, ContextWindowWarning)

# Token helpers
_CHARS_PER_TOKEN = 4

def estimate_tokens(messages: list[dict]) -> int:
    total_chars = sum(len(m.get("content", "")) for m in messages)
    return max(1, total_chars // _CHARS_PER_TOKEN)

def get_context_window(model: str) -> Optional[int]:
    try:
        info = ollama.show(model)
        model_info: dict = info.modelinfo or {}
        for key, value in model_info.items():
            if key.endswith(".context_length") and isinstance(value, int):
                return value
    except Exception:
        pass
    return None

def check_context_window(model: str, messages: list[dict]) -> tuple[int, Optional[int]]:
    used = estimate_tokens(messages)
    limit = get_context_window(model)
    if limit and used >= limit:
        raise ContextWindowWarning(used, limit)
    return used, limit

# Low-level file helpers

def _session_path(agent_name: str, session_name: str) -> Path:
    return get_agent_history_directory(agent_name) / f"{session_name}.json"

def _ensure_history_dir(agent_name: str) -> Path:
    history_dir = get_agent_history_directory(agent_name)
    history_dir.mkdir(parents=True, exist_ok=True)
    return history_dir

# Public API

def list_sessions(agent_name: str) -> list[dict]:
    """
    Return session metadata dicts for *agent_name*, sorted by updated_at
    descending (most-recent first).
    """
    history_dir = get_agent_history_directory(agent_name)
    if not history_dir.exists():
        return []

    sessions = []
    for path in sorted(history_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = json.loads(path.read_text())
            sessions.append(
                {
                    "session_name": data.get("session_name", path.stem),
                    "model": data.get("model", "unknown"),
                    "created_at": data.get("created_at", ""),
                    "updated_at": data.get("updated_at", ""),
                    "message_count": len([m for m in data.get("messages", []) if m.get("role") != "system"])
                }
            )
        except Exception:
            pass

    return sessions

def save_session(agent_name: str, session_name: str, model: str, 
                 messages: list[dict], *, overwrite: bool = False) -> Path:
    _ensure_history_dir(agent_name)
    path = _session_path(agent_name, session_name)

    if path.exists() and not overwrite:
        raise SessionAlreadyExistsError(session_name)

    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    created_at = now

    if path.exists():
        try:
            existing = json.loads(path.read_text())
            created_at = existing.get("created_at", now)
        except Exception:
            pass

    payload = {
        "session_name": session_name,
        "agent": agent_name,
        "model": model,
        "created_at": created_at,
        "updated_at": now,
        "messages": messages,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return path

def load_session(agent_name: str, session_name: str) -> tuple[list[dict], str]:
    """
    Load and return (messages, model) from a saved session.

    Raises SessionNotFoundError or HistoryCorruptedError.
    """
    path = _session_path(agent_name, session_name)
    if not path.exists():
        raise SessionNotFoundError(session_name)

    try:
        data = json.loads(path.read_text())
        return data["messages"], data.get("model", "")
    except (json.JSONDecodeError, KeyError) as exc:
        raise HistoryCorruptedError(session_name, str(exc)) from exc

def delete_session(agent_name: str, session_name: str) -> None:
    path = _session_path(agent_name, session_name)
    if not path.exists():
        raise SessionNotFoundError(session_name)
    path.unlink()

def delete_all_sessions(agent_name: str) -> int:
    history_dir = get_agent_history_directory(agent_name)
    if not history_dir.exists():
        return 0
    count = 0
    for path in history_dir.glob("*.json"):
        path.unlink()
        count += 1
    return count