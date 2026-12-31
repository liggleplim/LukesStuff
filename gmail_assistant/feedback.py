"""Feedback & improvement store (adapted from Pipeline_Logistics feedback.py).

Policy: nothing here ever sends email or silently changes behavior.
- Proposed rules start with status 'proposed'.
- Luke approves ('active') or rejects ('rejected') them in the HUD.
- Every labeled correction earns improvement points and feeds learner.py + promotion.py.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

from gmail_assistant.config import FEEDBACK_DIR

POINTS = {"training": 5, "correction": 3, "note": 1}
EXPLAIN_BONUS = 2


def _ensure_dir(base: Path | None = None) -> Path:
    b = Path(base) if base else FEEDBACK_DIR
    b.mkdir(parents=True, exist_ok=True)
    return b


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def _append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                rows.append(obj)
        except ValueError:
            continue
    return rows


def miss_key(area: str, subject: str, sender: str, received_at: str = "") -> str:
    raw = f"{area}|{subject}|{sender}|{received_at}".encode("utf-8", "replace")
    return hashlib.sha1(raw).hexdigest()[:16]


def record_miss(
    area: str,
    subject: str,
    sender: str = "",
    received_at: str = "",
    reason: str = "",
    snippet: str = "",
    *,
    base: Path | None = None,
) -> bool:
    b = _ensure_dir(base)
    key = miss_key(area, subject, sender, received_at)
    path = b / "misses.jsonl"
    if any(r.get("key") == key for r in _read_jsonl(path)):
        return False
    _append_jsonl(path, {
        "key": key,
        "at": _now(),
        "area": area,
        "subject": subject,
        "sender": sender,
        "received_at": received_at,
        "reason": reason,
        "snippet": (snippet or "")[:400],
    })
    return True


def record_label_feedback(
    *,
    message_id: str,
    sender: str,
    subject: str,
    snippet: str = "",
    label: str,
    predicted_label: str = "",
    note: str = "",
    base: Path | None = None,
) -> dict[str, Any]:
    """Save Luke's explicit verdict on an email ('Client-Inquiries' | 'Unwanted' | 'Personal' | 'Other')."""
    kind = "correction" if (predicted_label and predicted_label != label) else "training"
    b = _ensure_dir(base)
    sid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    pts = POINTS[kind] + (EXPLAIN_BONUS if note.strip() else 0)
    doc = {
        "id": sid,
        "at": _now(),
        "kind": kind,
        "message_id": message_id,
        "sender": sender,
        "subject": subject,
        "snippet": (snippet or "")[:400],
        "label": label,
        "predicted_label": predicted_label,
        "note": note.strip(),
        "points": pts,
    }
    sub_dir = b / "submissions"
    sub_dir.mkdir(exist_ok=True)
    tmp = sub_dir / f"{sid}.json.tmp"
    tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, sub_dir / f"{sid}.json")
    _append_jsonl(b / "points.jsonl", {"at": doc["at"], "id": sid, "kind": kind, "points": pts})
    return doc


def submissions(*, base: Path | None = None) -> list[dict[str, Any]]:
    b = _ensure_dir(base)
    sub_dir = b / "submissions"
    if not sub_dir.exists():
        return []
    out: list[dict[str, Any]] = []
    for p in sorted(sub_dir.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                out.append(data)
        except (OSError, ValueError):
            continue
    return out


def total_points(*, base: Path | None = None) -> int:
    b = _ensure_dir(base)
    return sum(int(r.get("points", 0)) for r in _read_jsonl(b / "points.jsonl"))


def dismiss_miss(key: str, *, base: Path | None = None) -> None:
    b = _ensure_dir(base)
    _append_jsonl(b / "dismissed.jsonl", {"key": key, "at": _now()})


# --- Rule proposals -----------------------------------------------------------------
def _proposals_path(base: Path | None = None) -> Path:
    return _ensure_dir(base) / "proposals.json"


def load_proposals(*, base: Path | None = None) -> list[dict[str, Any]]:
    p = _proposals_path(base)
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def save_proposals(proposals: list[dict[str, Any]], *, base: Path | None = None) -> Path:
    p = _proposals_path(base)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(proposals, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return p


def add_proposal(
    *,
    name: str,
    target_label: str,
    match: dict[str, list[str]],
    support: int = 0,
    precision: float = 0.0,
    reason: str = "",
    status: str = "proposed",
    base: Path | None = None,
) -> dict[str, Any]:
    proposals = load_proposals(base=base)
    fp = hashlib.sha1(json.dumps({"target_label": target_label, "match": match}, sort_keys=True).encode()).hexdigest()[:10]
    for existing in proposals:
        if existing.get("id") == fp:
            existing["support"] = support
            existing["precision"] = precision
            save_proposals(proposals, base=base)
            return existing
    item = {
        "id": fp,
        "created_at": _now(),
        "name": name,
        "target_label": target_label,
        "match": match,
        "support": support,
        "precision": round(precision, 3),
        "reason": reason,
        "status": status,  # proposed | active | rejected
    }
    proposals.append(item)
    save_proposals(proposals, base=base)
    return item


def set_proposal_status(rule_id: str, status: str, *, base: Path | None = None) -> dict[str, Any] | None:
    if status not in ("proposed", "active", "rejected"):
        raise ValueError(f"invalid status: {status}")
    proposals = load_proposals(base=base)
    for item in proposals:
        if item.get("id") == rule_id:
            item["status"] = status
            item["updated_at"] = _now()
            save_proposals(proposals, base=base)
            return item
    return None


def active_rules(*, target_label: str | None = None, base: Path | None = None) -> list[dict[str, Any]]:
    items = [p for p in load_proposals(base=base) if p.get("status") == "active"]
    if target_label:
        tl = target_label.lower()
        items = [p for p in items if str(p.get("target_label", "")).lower() == tl]
    return items


# --- General notes for the next automated review ---------------------------------------
def add_review_note(
    note: str,
    *,
    category: str = "general",
    base: Path | None = None,
) -> dict[str, Any]:
    """Save a freeform instruction/context note for the next agentic review pass."""
    text = (note or "").strip()
    if not text:
        raise ValueError("note cannot be empty")
    b = _ensure_dir(base)
    item = {
        "id": "note-" + uuid.uuid4().hex[:8],
        "at": _now(),
        "category": (category or "general").strip(),
        "note": text,
        "status": "open",
    }
    _append_jsonl(b / "review_notes.jsonl", item)
    _append_jsonl(b / "points.jsonl", {"at": item["at"], "id": item["id"], "kind": "note", "points": POINTS["note"]})
    return item


def load_review_notes(*, limit: int = 50, base: Path | None = None) -> list[dict[str, Any]]:
    b = _ensure_dir(base)
    rows = _read_jsonl(b / "review_notes.jsonl")
    return list(reversed(rows[-limit:]))
