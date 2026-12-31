"""Lightweight debugging & audit log so future reviews run on real hard data."""
from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

from gmail_assistant.config import DATA_DIR

DEFAULT_AUDIT_LOG = DATA_DIR / "audit_log.jsonl"


def log_event(
    *,
    kind: str,
    message_id: str = "",
    sender: str = "",
    subject: str = "",
    classification: str = "",
    layer: str = "",
    action: str = "",
    tokens_saved: bool = False,
    reasons: list[str] | tuple[str, ...] = (),
    detail: str = "",
    path: Path | None = None,
) -> dict[str, Any]:
    p = Path(path) if path else DEFAULT_AUDIT_LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "kind": kind,
        "message_id": message_id,
        "sender": sender,
        "subject": (subject or "")[:120],
        "classification": classification,
        "layer": layer,
        "action": action,
        "tokens_saved": tokens_saved,
        "reasons": list(reasons),
        "detail": (detail or "")[:300],
    }
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_events(*, limit: int = 50, path: Path | None = None) -> list[dict[str, Any]]:
    p = Path(path) if path else DEFAULT_AUDIT_LOG
    if not p.exists():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                rows.append(obj)
        except ValueError:
            continue
    return list(reversed(rows[-limit:]))


def summarize_events(*, path: Path | None = None) -> dict[str, Any]:
    events = read_events(limit=500, path=path)
    by_kind = Counter(e.get("kind", "unknown") for e in events)
    by_class = Counter(str(e.get("classification", "")).upper() for e in events if e.get("classification"))
    saved = sum(1 for e in events if e.get("tokens_saved"))
    return {
        "total": len(events),
        "tokens_saved": saved,
        "by_kind": dict(by_kind),
        "by_classification": dict(by_class),
    }
