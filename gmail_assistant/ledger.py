"""Deduplication ledger so the assistant never spends tokens twice on the same message."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from gmail_assistant.config import DATA_DIR

DEFAULT_LEDGER_PATH = DATA_DIR / "seen_ledger.json"


def load_ledger(path: Path | None = None) -> dict[str, dict[str, Any]]:
    p = Path(path) if path else DEFAULT_LEDGER_PATH
    try:
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        pass
    return {}


def save_ledger(ledger: dict[str, dict[str, Any]], path: Path | None = None) -> Path:
    p = Path(path) if path else DEFAULT_LEDGER_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(ledger, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(p)
    return p


def has_seen(message_id: str, path: Path | None = None) -> bool:
    if not message_id:
        return False
    return message_id in load_ledger(path)


def record_seen(
    message_id: str,
    *,
    classification: str,
    layer: str,
    thread_id: str = "",
    tokens_saved: bool = False,
    path: Path | None = None,
) -> bool:
    """Record a processed message_id. Returns True if newly recorded, False if duplicate."""
    if not message_id:
        return False
    ledger = load_ledger(path)
    if message_id in ledger:
        return False
    ledger[message_id] = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "thread_id": thread_id,
        "classification": classification,
        "layer": layer,
        "tokens_saved": tokens_saved,
    }
    save_ledger(ledger, path)
    return True
