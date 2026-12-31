"""Phase 5b: Read-only vertical integration bridge to c:\\Scripts\\Pipeline (job-application hub)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PIPELINE_ROOT = Path(r"C:\Scripts\Pipeline")
REPLY_REPORT = PIPELINE_ROOT / "data" / "gmail-connector-reply-report-latest.json"
INTERVIEW_REPORT = PIPELINE_ROOT / "data" / "gmail-connector-interview-requests-latest.json"


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_career_pulse(*, pipeline_root: Path | None = None) -> dict[str, Any]:
    """Return a compact, strictly read-only summary from Pipeline."""
    root = Path(pipeline_root) if pipeline_root else PIPELINE_ROOT
    if not root.is_dir():
        return {"available": False, "path": str(root), "interviews": 0, "replies": 0, "summary": "Pipeline folder not found."}

    rep_path = root / "data" / "gmail-connector-reply-report-latest.json"
    int_path = root / "data" / "gmail-connector-interview-requests-latest.json"
    rep = _read_json(rep_path)
    inter = _read_json(int_path)

    replies = 0
    recent_replies: list[dict[str, str]] = []
    if isinstance(rep, dict):
        for key in ("replies", "events", "observations", "messages"):
            if isinstance(rep.get(key), list):
                rows = rep[key]
                replies = len(rows)
                for row in rows[:5]:
                    if isinstance(row, dict):
                        recent_replies.append({
                            "company": str(row.get("company") or row.get("sender") or row.get("from") or "—")[:60],
                            "subject": str(row.get("subject") or row.get("title") or "—")[:90],
                            "status": str(row.get("classification") or row.get("status") or "reply")[:30],
                        })
                break
        if not replies and isinstance(rep.get("summary"), dict):
            replies = int(rep["summary"].get("total", 0) or 0)
    elif isinstance(rep, list):
        replies = len(rep)

    interviews = 0
    recent_interviews: list[dict[str, str]] = []
    if isinstance(inter, dict):
        for key in ("interviews", "requests", "items"):
            if isinstance(inter.get(key), list):
                rows = inter[key]
                interviews = len(rows)
                for row in rows[:5]:
                    if isinstance(row, dict):
                        recent_interviews.append({
                            "company": str(row.get("company") or row.get("sender") or "—")[:60],
                            "subject": str(row.get("subject") or row.get("role") or "—")[:90],
                            "status": str(row.get("status") or "interview")[:30],
                        })
                break
    elif isinstance(inter, list):
        interviews = len(inter)

    return {
        "available": True,
        "path": str(root),
        "has_reply_report": rep_path.is_file(),
        "has_interview_report": int_path.is_file(),
        "replies": replies,
        "interviews": interviews,
        "recent_replies": recent_replies,
        "recent_interviews": recent_interviews,
        "summary": (
            f"Connected (read-only): {interviews} interview request(s), {replies} reply event(s)."
            if (rep_path.is_file() or int_path.is_file())
            else "Connected (read-only): waiting for latest Pipeline reply report."
        ),
    }
