"""Template library & draft-vs-sent voice learner (inspired by Pipeline_Logistics draft_outcome_watch).

Policy:
- Never auto-sends mail.
- Tracks starter templates + every custom sent reply / draft edit Luke logs.
- Computes objective style metrics (length, greeting, sentence count, edit ratio)
  with zero LLM tokens so the assistant steadily mimics Luke's real voice.
"""
from __future__ import annotations

import difflib
import json
import os
import re
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

from gmail_assistant.config import DATA_DIR, SIGN_OFF

DEFAULT_TEMPLATES_PATH = DATA_DIR / "templates.json"
DEFAULT_SENT_LOG_PATH = DATA_DIR / "sent_style_log.jsonl"

_GREETING_RE = re.compile(r"^\s*(hi|hey|hello|dear|good\s+(?:morning|afternoon|evening))\b", re.IGNORECASE)
_SENTENCE_SPLIT_RE = re.compile(r"[.!?]+(?:\s|$)")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def default_templates() -> list[dict[str, Any]]:
    return [
        {
            "id": "tpl-ongoing-thread",
            "name": "Ongoing Client Thread",
            "scenario": "REAL_CLIENT_THREAD",
            "subject_hint": "Re: ...",
            "body": (
                "Hey {first_name}!\n\n"
                "{direct_answer}\n\n"
                "Let me know if you have any other questions as things come together!\n\n"
                f"{SIGN_OFF}"
            ),
            "status": "active",
            "uses": 0,
        },
        {
            "id": "tpl-new-inquiry",
            "name": "New Wedding Inquiry",
            "scenario": "NEW_INQUIRY",
            "subject_hint": "Re: Wedding Videography Inquiry",
            "body": (
                "Hey {first_name}!\n\n"
                "Congrats to you both — I would love to hear more about your day! "
                "I'm currently checking availability for {date} and would love to hop on a quick call or send over package details.\n\n"
                f"{SIGN_OFF}"
            ),
            "status": "active",
            "uses": 0,
        },
        {
            "id": "tpl-past-footage",
            "name": "Past Wedding Footage Request",
            "scenario": "REAL_CLIENT_THREAD",
            "subject_hint": "Re: Past wedding footage",
            "body": (
                "Hey {first_name}!\n\n"
                "So great to hear from you! I'll check the archive for your footage and send you an updated link as soon as I pull it up.\n\n"
                f"{SIGN_OFF}"
            ),
            "status": "active",
            "uses": 0,
        },
        {
            "id": "tpl-video-delivery",
            "name": "Video Delivery (Vimeo + Dropbox)",
            "scenario": "REAL_CLIENT_THREAD",
            "subject_hint": "Wedding Film | {couple}",
            "body": (
                "Hi {couple},\n\n"
                "It was such an absolute pleasure capturing your wedding day, you both were delightful to work with! "
                "Your film is ready and I hope you love reliving every moment of it.\n\n"
                "Here are both links:\n"
                "- Vimeo (for immediate viewing and sharing): {vimeo_link}\n"
                "- Dropbox (full downloadable files plus ceremony & toasts): {dropbox_link}\n\n"
                f"{SIGN_OFF}"
            ),
            "status": "active",
            "uses": 0,
        },
        {
            "id": "tpl-pricing-followup",
            "name": "Pricing / Package Follow-Up",
            "scenario": "NEW_INQUIRY",
            "subject_hint": "Re: Packages & Pricing",
            "body": (
                "Hey {first_name}!\n\n"
                "Thanks for reaching out! Our packages depend on coverage hours and deliverables — "
                "{pricing_line} I'm happy to tailor something to your timeline.\n\n"
                f"{SIGN_OFF}"
            ),
            "status": "active",
            "uses": 0,
        },
    ]


def load_templates(path: Path | None = None) -> list[dict[str, Any]]:
    p = Path(path) if path else DEFAULT_TEMPLATES_PATH
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return data
        except (OSError, ValueError):
            pass
    return default_templates()


def save_templates(templates: list[dict[str, Any]], path: Path | None = None) -> Path:
    p = Path(path) if path else DEFAULT_TEMPLATES_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(templates, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return p


def upsert_template(
    *,
    template_id: str = "",
    name: str,
    scenario: str = "REAL_CLIENT_THREAD",
    subject_hint: str = "",
    body: str,
    status: str = "active",
    path: Path | None = None,
) -> list[dict[str, Any]]:
    items = load_templates(path)
    if template_id:
        for it in items:
            if it.get("id") == template_id:
                it["name"] = name.strip() or it.get("name", "")
                it["scenario"] = scenario or it.get("scenario", "REAL_CLIENT_THREAD")
                it["subject_hint"] = subject_hint
                it["body"] = body
                it["status"] = status
                it["updated_at"] = _now()
                save_templates(items, path)
                return items
    items.append({
        "id": template_id or ("tpl-" + uuid.uuid4().hex[:6]),
        "name": name.strip() or "Custom Template",
        "scenario": scenario,
        "subject_hint": subject_hint.strip(),
        "body": body,
        "status": status,
        "uses": 0,
        "updated_at": _now(),
    })
    save_templates(items, path)
    return items


def analyze_text_style(text: str) -> dict[str, Any]:
    """Extract lightweight style features from a sent email body."""
    cleaned = (text or "").strip()
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    words = cleaned.split()
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(cleaned) if s.strip()]
    greeting_match = _GREETING_RE.match(cleaned)
    greeting = greeting_match.group(1).capitalize() if greeting_match else ""
    tail = "\n".join(lines[-2:]) if len(lines) >= 2 else (lines[-1] if lines else "")
    has_xluke = "xluke" in cleaned.lower()
    exclamations = cleaned.count("!")
    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "paragraph_count": len([blk for blk in re.split(r"\n\s*\n", cleaned) if blk.strip()]),
        "greeting": greeting,
        "exclamations": exclamations,
        "has_xluke_signoff": has_xluke,
        "tail": tail[:80],
    }


def record_sent_example(
    *,
    scenario: str = "custom",
    template_id: str = "",
    subject: str = "",
    draft_text: str = "",
    sent_text: str,
    note: str = "",
    path: Path | None = None,
    templates_path: Path | None = None,
) -> dict[str, Any]:
    """Log a sent email (and optional original draft) to measure edits & learn style."""
    sent = (sent_text or "").strip()
    draft = (draft_text or "").strip()
    similarity = (
        round(difflib.SequenceMatcher(None, draft, sent).ratio(), 3)
        if draft
        else 1.0
    )
    edited = bool(draft and draft != sent)
    entry = {
        "id": "sent-" + uuid.uuid4().hex[:8],
        "ts": _now(),
        "scenario": scenario,
        "template_id": template_id,
        "subject": (subject or "")[:120],
        "draft_text": draft[:2000],
        "sent_text": sent[:2000],
        "edited": edited,
        "similarity": similarity,
        "edit_pct": round((1.0 - similarity) * 100, 1) if draft else 0.0,
        "note": (note or "").strip(),
        "features": analyze_text_style(sent),
    }
    p = Path(path) if path else DEFAULT_SENT_LOG_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    if template_id:
        tpls = load_templates(templates_path)
        for t in tpls:
            if t.get("id") == template_id:
                t["uses"] = int(t.get("uses", 0)) + 1
                save_templates(tpls, templates_path)
                break
    return entry


def load_sent_examples(*, limit: int = 50, path: Path | None = None) -> list[dict[str, Any]]:
    p = Path(path) if path else DEFAULT_SENT_LOG_PATH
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


def compute_voice_profile(*, path: Path | None = None) -> dict[str, Any]:
    """Aggregate Luke's learned style profile from real sent emails."""
    rows = load_sent_examples(limit=200, path=path)
    if not rows:
        return {
            "count": 0,
            "avg_words": 0,
            "avg_sentences": 0,
            "avg_edit_pct": 0.0,
            "preferred_greeting": "Hey",
            "xluke_signoff_rate": 100.0,
            "avg_exclamations": 0.0,
            "notes": [],
        }
    feats = [r.get("features") or analyze_text_style(r.get("sent_text", "")) for r in rows]
    greetings = Counter(f.get("greeting", "") for f in feats if f.get("greeting"))
    with_draft = [r for r in rows if r.get("draft_text")]
    avg_edit = (
        round(sum(float(r.get("edit_pct", 0.0)) for r in with_draft) / len(with_draft), 1)
        if with_draft
        else 0.0
    )
    xluke_hits = sum(1 for f in feats if f.get("has_xluke_signoff"))
    return {
        "count": len(rows),
        "avg_words": round(sum(int(f.get("word_count", 0)) for f in feats) / len(feats), 1),
        "avg_sentences": round(sum(int(f.get("sentence_count", 0)) for f in feats) / len(feats), 1),
        "avg_edit_pct": avg_edit,
        "preferred_greeting": greetings.most_common(1)[0][0] if greetings else "Hey",
        "xluke_signoff_rate": round((xluke_hits / len(feats)) * 100, 1),
        "avg_exclamations": round(sum(int(f.get("exclamations", 0)) for f in feats) / len(feats), 1),
        "notes": [r["note"] for r in rows if r.get("note")][:8],
    }
